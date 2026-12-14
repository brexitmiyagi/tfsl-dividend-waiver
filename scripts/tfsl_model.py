"""TFS Financial (TFSL): dividend coverage, housing stress, scenario value and the second-step math.
Inputs are filing, FDIC, FHFA, Fed, Treasury and Nasdaq figures pulled 11-15 Dec 2026, unless a line says ASSUMPTION.
Prices: TFSL close $14.21 and 10-year Treasury 4.86% on 14 Dec 2026.
Sections: 1-2 loss model calibrated to 2008-12, 3 bottom-up NII, 4 three-year P&L, 5 capital after stress,
6 housing base rates, 7 scenario value, 8 waiver value, 9 second step, 10 liquidity, 11 rating grid and fully converted value."""
import math, csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
RESULTS = os.path.join(HERE, '..', 'results')
OUT = []
def p(*a):
    s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
def ncdf(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))

# ---------------- shared inputs (FY2026 10-K, 29 Oct 2026 8-K, XBRL) ----------------
TAX = 28.138 / 128.854            # FY2026 effective tax rate
PUB_SH = 53.264313                # public shares (281.38m less MHC 227.12m), 10-K cover
ALL_SH = 280.383445
DIL = 280.475264                  # Q4 FY26 diluted
DPS = 1.27
PUB_DIV = DPS * PUB_SH            # $m
T1 = 1786.705                     # Association Tier 1, $m (10-K = FDIC RBCT1J)
LEV = 0.09918                     # Association Tier 1 leverage (FDIC)
LEV_ASSETS = T1 / LEV
ALLL_HE = 24.7 + 12.6             # allowance on HELOCs + home equity loans (10-K)

# ======================= 1-2. LOSS MODEL =======================
# Today's book: drawn HELOC principal in draw period and current mean CLTV by state (10-K table); HE loans 52%
HELOC26 = {'OH': (974.407, 43), 'FL': (916.412, 47), 'CA': (778.975, 51), 'Other': (1860.079, 51)}
HEL26 = {'OH': (226.089, 52), 'FL': (182.908, 52), 'CA': (198.508, 52), 'Other': (473.128, 52)}
# 2009 book: drawn HELOC by state and mean CLTV at origination (FY2009 10-K table); FDIC closed-end junior liens $319m, state split unknown -> pro rata
HELOC09 = {'OH': (1044.623, 63), 'FL': (808.450, 63), 'CA': (309.973, 68), 'Other': (501.939, 64)}
TARGET80 = (253.612 + 1.012 + 2.123) / (4631.565 - 2.057)   # 10-K current-CLTV table, HELOCs at or above 80%
FULL = {'OH': -0.129, 'FL': -0.447, 'CA': -0.410, 'Other': -0.190}   # FHFA all-transactions 2006-12 peak to trough
HALF = {k: v / 2 for k, v in FULL.items()}
DFAST = {k: -0.30 for k in FULL}                                       # Fed 2026 severely adverse: house prices down 30%
BASE_BANDS = [(0, 80, 0.02, 0.30), (80, 90, 0.06, 0.60), (90, 100, 0.10, 0.80), (100, 999, 0.20, 1.00)]  # ASSUMPTION: PD, LGD

def make_shape(kind, mean, sd):
    """Return CDF of CLTV for a book with this mean and dispersion."""
    if kind == 'normal':
        return lambda x: ncdf((x - mean) / sd)
    if kind == 'lognormal':
        s2 = math.log(1 + (sd / mean) ** 2); mu = math.log(mean) - s2 / 2; s = math.sqrt(s2)
        return lambda x: ncdf((math.log(max(x, 1e-9)) - mu) / s)
    if kind == 'student_t4':   # fat tails; scale so variance matches
        sc = sd / math.sqrt(2.0)
        def cdf(x):
            t = (x - mean) / sc; v = 4.0
            # regularized incomplete beta for v=4: closed form of t-dist cdf
            # exact CDF for df=4
            c = 0.5 + (3 / 8) * (t / math.sqrt(1 + t * t / 4)) * (1 - (1 / 12) * (t * t / (1 + t * t / 4)))
            return min(max(c, 0.0), 1.0)
        return cdf
    raise ValueError(kind)

def share_above(book, kind, sd, thr=80):
    tot = sum(b for b, _ in book.values())
    return sum(b * (1 - make_shape(kind, m, sd)(thr)) for b, m in book.values()) / tot

def calib_sd(kind):
    lo, hi = 0.5, 60
    for _ in range(80):
        mid = (lo + hi) / 2
        if share_above(HELOC26, kind, mid) < TARGET80: lo = mid
        else: hi = mid
    return mid

def loss(book, shock, kind, sd, mult=1.0):
    L = 0; tot = 0; over = {80: 0, 90: 0, 100: 0}
    for s, (b, m) in book.items():
        f = 1 + shock.get(s, 0); mm = m / f; sds = sd / f
        cdf = make_shape(kind, mm, sds); tot += b
        for lo, hi, pd, lgd in BASE_BANDS:
            w = cdf(hi) - (cdf(lo) if lo > 0 else 0)
            L += b * w * min(pd * mult, 1.0) * lgd
        for t in over: over[t] += b * (1 - cdf(t))
    return L, tot, over

p('=== 1. Loss model calibrated to Third Federal 2008-12 ===')
p('Reported HELOC share at current CLTV >= 80%:', round(TARGET80 * 100, 2), '%')
HIST = 0.0849     # FDIC: 2008-12 home equity net charge-offs / average balance
results = {}
for kind in ['normal', 'lognormal', 'student_t4']:
    sd = calib_sd(kind)
    # 2009 book shocked from origination CLTV by full peak-to-trough (ASSUMPTION: lines originated near the peak)
    L09, T09, _ = loss(HELOC09, FULL, kind, sd)
    raw = L09 / T09
    lo, hi = 0.1, 20
    for _ in range(80):
        mid = (lo + hi) / 2
        r = loss(HELOC09, FULL, kind, sd, mid)[0] / T09
        if r < HIST: lo = mid
        else: hi = mid
    mult = mid
    res = {}
    for name, sh in [('today, no shock', {}), ('half 2006-12', HALF), ('repeat 2006-12', FULL), ('DFAST 2026 -30% all states', DFAST)]:
        a = loss(HELOC26, sh, kind, sd, mult); b = loss(HEL26, sh, kind, sd, mult)
        res[name] = (a[0] + b[0], a[1] + b[1], {t: a[2][t] + b[2][t] for t in a[2]})
    results[kind] = (sd, raw, mult, res)
    p(f'\nshape={kind}: calibrated sd {sd:.1f}; uncalibrated model on 2009 book = {raw*100:.2f}% vs actual 8.49% -> PD multiplier {mult:.2f}')
    p('scenario | book >=80 | >=90 | >=100 | loss $m | loss %')
    for name, (L, T, ov) in res.items():
        p(f'{name} | {ov[80]:.0f} | {ov[90]:.0f} | {ov[100]:.0f} | {L:.0f} | {L/T*100:.2f}')
p('\nCheck vs Fed DFAST 2026 severely adverse (big banks, 9 quarters, house prices -30%): junior liens and HELOCs loss rate 3.2%')
NORMAL = results['normal']
LOSS_REPEAT = NORMAL[3]['repeat 2006-12'][0]
LOSS_HALF = NORMAL[3]['half 2006-12'][0]
LOSS_DFAST = NORMAL[3]['DFAST 2026 -30% all states'][0]
rng = [results[k][3]['repeat 2006-12'][0] for k in results]
p(f'Repeat-2006-12 loss across shapes: {min(rng):.0f} to {max(rng):.0f} $m (spread {max(rng)-min(rng):.0f})')

# ======================= 3. BOTTOM-UP NII =======================
p('\n=== 3. Bottom-up NII (period-end balances and yields, FY2026 10-K) ===')
assets = [  # balance $m, yield %
    ('Fixed <=10y', 456.313, 2.78), ('Fixed >10y', 6769.103, 4.50), ('ARMs', 3502.507, 4.69),
    ('HELOCs', 4593.855, 6.24), ('Home equity loans', 1080.633, 6.84), ('Construction/other', 33.220, 5.93),
    ('Cash (interest-bearing)', 421.247, 3.90),        # ASSUMPTION: earns ~3.90% (fed funds 4.00-4.25 from 10 Dec)
    ('AFS securities/MBS', 494.637, 3.56),             # FY26 average MBS/securities yields
    ('FHLB stock', 247.219, 7.39)]
liabs = [
    ('Checking+savings (non-CD)', 10179.201 - 7605.753, 1.15),   # FY26 average blended cost of checking+savings
    ('CDs <=12m', 5255.579, 3.44), ('CDs >12m', 7605.753 - 5255.579, (7605.753*3.51 - 5255.579*3.44)/(7605.753-5255.579)),
    ('Borrowings <=12m', 2571.000, 3.70), ('Borrowings >12m', 5723.895 - 2571.0, (5723.895*3.63 - 2571*3.70)/(5723.895-2571))]
inc = sum(b * y / 100 for _, b, y in assets); exp = sum(b * y / 100 for _, b, y in liabs)
SPOT = inc - exp
p(f'Spot annualized interest income {inc:.1f}, expense {exp:.1f}, NII {SPOT:.1f} $m')
p(f'Compare: Q4 FY26 actual x4 = {86.914*4:.1f}; management 10-K base NII next 12m = 395.2; FY26 actual 321.8')

# FY2027 drivers (ASSUMPTIONS flagged)
CD_ROLL = 4.30          # ASSUMPTION: maturing CDs renew near the middle of Third Federal's 14 Dec 2026 offers (4.00%-4.65% on core terms)
BORR_ROLL = 4.40        # ASSUMPTION: maturing borrowings/swaps reset near fed funds 4.00-4.25 plus spread
PRIME_AVG_CHG = 0.50    # Dec 2026 +25bp in full year, 2027 SEP +50bp mid-year -> ~+0.50 average (ASSUMPTION)
ARM_RESET_CHG = 0.50    # ASSUMPTION: $2.593bn ARMs resetting in FY27 at 4.38% reprice +50bp
HE_GROWTH = 500.0       # ASSUMPTION: home equity balances +$500m in FY27 (FY26: +$871m)
HE_NEW_SPREAD = 6.60 - CD_ROLL
def nii_fy27(cd=CD_ROLL, borr=BORR_ROLL, prime=PRIME_AVG_CHG):
    d = {}
    d['CDs repricing'] = -5255.579 * (cd - 3.44) / 100
    d['Borrowings repricing'] = -2571.0 * (borr - 3.70) / 100
    d['HELOCs at prime'] = 4593.855 * prime / 100
    d['ARM resets'] = 2592.732 * ARM_RESET_CHG / 100
    d['Home equity growth, funded at CD rate'] = HE_GROWTH * (6.60 - cd) / 100 * 0.5   # half-year average
    return SPOT + sum(d.values()), d
N27, drivers = nii_fy27()
for k, v in drivers.items(): p(f'  {k}: {v:+.1f}')
p(f'FY2027 NII base {N27:.1f} $m')
p('Sensitivity of FY27 NII to CD renewal rate: ' + ', '.join(f'{c:.2f}% -> {nii_fy27(cd=c)[0]:.0f}' for c in (4.00, 4.30, 4.60)))
p('Sensitivity to prime path: ' + ', '.join(f'{x:+.2f}pp -> {nii_fy27(prime=x)[0]:.0f}' for x in (0.0, 0.25, 0.5, 0.75)))

# ======================= 4. THREE-YEAR P&L =======================
p('\n=== 4. Three-year P&L and coverage ===')
NONII = 30.0                       # FY26 actual 30.0
NIE0 = (59.701 - 2.5) * 4          # Q4 FY26 ex pension settlement, annualized
def pnl(nii_path, prov_path, label):
    rows = []; nie = NIE0
    for i, fy in enumerate((2027, 2028, 2029)):
        if i: nie *= 1.03            # ASSUMPTION: expenses +3%/yr
        pre = nii_path[i] + NONII - nie - prov_path[i]
        ni = pre * (1 - TAX)
        rows.append(dict(fy=fy, nii=nii_path[i], nie=nie, prov=prov_path[i], ni=ni, eps=ni / DIL, cover=ni / PUB_DIV))
    p(label + ': FY | NII | expense | provision | NI | EPS | NI/public dividend')
    for r in rows: p(f"{r['fy']} | {r['nii']:.0f} | {r['nie']:.0f} | {r['prov']:.0f} | {r['ni']:.1f} | {r['eps']:.3f} | {r['cover']:.2f}x")
    return rows
base_nii = [N27, N27 * 1.02, N27 * 1.04]                 # ASSUMPTION: +2%/yr after FY27
base = pnl(base_nii, [8.2, 8.5, 8.8], 'BASE')
st_nii = [N27, N27 * (1 - 0.1037), N27 * (1 - 0.1037)]   # 10-K -200bp NII sensitivity from FY28 (Fed cuts into a downturn)
stress = pnl(st_nii, [8.2 + 0.3 * LOSS_REPEAT, 8.5 + 0.4 * LOSS_REPEAT, 8.8 + 0.3 * LOSS_REPEAT], 'STRESS (repeat 2006-12, calibrated)')
sev_loss = HIST * (5611.0)
severe = pnl(st_nii, [8.2 + 0.3 * sev_loss, 8.5 + 0.4 * sev_loss, 8.8 + 0.3 * sev_loss], 'SEVERE (own 8.49% history on today\'s book)')

# ======================= 5. CAPITAL AFTER STRESS =======================
p('\n=== 5. Association Tier 1 leverage after stress (5% = well capitalized) ===')
def capital(rows, upstream, label):
    t1 = T1; out = []
    for r, up in zip(rows, upstream):
        t1 = t1 + r['ni'] - up        # ASSUMPTION: Association NI ~ consolidated NI; assets flat
        out.append(t1 / LEV_ASSETS * 100)
    p(label + ': ' + ', '.join(f"FY{r['fy']} {x:.2f}%" for r, x in zip(rows, out)))
    return out
capital(base, [65, 65, 65], 'Base, $65m/yr upstream (FY26 level)')
capital(stress, [65, 0, 0], 'Stress, upstream stops after FY27')
capital(severe, [65, 0, 0], 'Severe, upstream stops after FY27')
p(f'Starting leverage {LEV*100:.2f}% on ~{LEV_ASSETS:,.0f} $m average assets')

# ======================= 6. HOUSING BASE RATES =======================
p('\n=== 6. Housing base rates, FHFA state HPI 1975-2026 ===')
def series(s):
    with open(os.path.join(DATA, f'hpifull_{s}.csv')) as f:
        return [(a, float(b)) for a, b in list(csv.reader(f))[1:] if b not in ('', '.')]
for s in ('FLSTHPI', 'CASTHPI'):
    r = series(s); n = len(r)
    w = [r[i + 8][1] / r[i][1] - 1 for i in range(n - 8)]
    p(f'{s}: 2-year windows with a fall >=10%: {sum(x <= -0.10 for x in w)} of {len(w)} ({sum(x <= -0.10 for x in w)/len(w)*100:.1f}%); >=5%: {sum(x <= -0.05 for x in w)/len(w)*100:.1f}%')
    last = -99
    for i in range(2, n):
        if r[i][1] < r[i - 1][1] < r[i - 2][1]:
            if i - last > 8:
                fut = min(r[j][1] for j in range(i, min(i + 9, n))) / r[i][1] - 1
                p(f'   two-quarter dip onset {r[i][0]}: worst level in next 2y {fut*100:+.1f}%' + ('' if i + 8 < n else ' (in progress)'))
            last = i
p('Read: of 6 completed two-quarter-dip onsets in FL and CA since 1975, 2 became major declines (2007). 2026 Q3 is a new onset in both.')

# ======================= 7. SCENARIO EV =======================
p('\n=== 7. Scenario EV, 12 months ===')
PX = 14.21; UST = 4.86; SPR = DPS / PX * 100 - UST; BV = 2006.359 / ALL_SH
def price(spread, ust=UST): return DPS / ((spread + ust) / 100)
# Probabilities grounded in section 6 (ASSUMPTION mapping):
#  housing stress: ~1/3 of past dip onsets became declines over 2 years -> ~15% within 12 months
#  waiver objection within 12m: severe path (1/3) x regulator acts (2010: yes, 1 of 1, haircut to 1/2) x arrives inside 12m (1/4) ~ 4%
SC = [('Base, spread unchanged', None, price(SPR), DPS),
      ('Rule final, spread to 25th pct 3.29pp', 0.15, price(3.29), DPS),
      ('10-yr +100bp, same spread', 0.12, price(SPR, UST + 1), DPS),
      ('Housing stress, dividend kept, spread 5.65pp', 0.15, price(5.65), DPS),
      ('Waiver objection: $0.24 dividend, price to 1.0x book (reference)', 0.04, BV, 0.24)]
pb = 1 - sum(x[1] for x in SC[1:])
SC[0] = (SC[0][0], pb, SC[0][2], SC[0][3])
ev = sum(pr * ((pp + d) / PX - 1) for _, pr, pp, d in SC); evp = sum(pr * pp for _, pr, pp, d in SC)
for n, pr, pp, d in SC: p(f'{n} | {pr:.2f} | ${pp:.2f} | ${d} | {((pp+d)/PX-1)*100:+.1f}%')
p(f'Expected 12m total return {ev*100:.1f}%; probability-weighted price (target) ${evp:.2f}')
p(f'Spread {SPR:.2f}pp / 51% = {SPR/51*100:.1f}% a year: UPPER BOUND on implied suspension odds (spread also pays for duration, liquidity, governance)')

# ======================= 8. WAIVER VALUE =======================
p('\n=== 8. What the waiver is worth to public holders ===')
# Waiver PV: excess dividend per public share = DPS - EPS
eps27 = base[0]['eps']; excess = DPS - eps27
for yrs in (5, 10, 20):
    for r in (0.09, 0.11):
        pv = excess * (1 - (1 + r) ** -yrs) / r
        p(f'  PV of waiver-funded excess ${excess:.2f}/yr for {yrs}y at {r:.0%}: ${pv:.2f}')

# ======================= 9. SECOND STEP =======================
p('\n=== 9. Second-step conversion value to current public holders ===')
E = 2006.359; PUBFR = PUB_SH / ALL_SH; COST = 0.02
p(f'Public ownership {PUBFR*100:.2f}% (12 CFR 239.8(d)(5): waived dividends not considered in the exchange ratio for grandfathered MHCs)')
for k in (0.70, 0.80, 0.90):    # ASSUMPTION: appraised pro forma price/book range typical for conversions
    V = k * E / (1 - k * (1 - PUBFR) * (1 - COST))
    pub_val = PUBFR * V; per = pub_val / PUB_SH
    newbv = E + (1 - PUBFR) * V * (1 - COST)
    for trade in (0.85, 1.00):
        p(f'  appraisal at {k:.2f}x pro forma book: market value ${V:,.0f}m, exchange ratio {per/10:.3f} new $10 shares, worth ${per:.2f} at $10; if it then trades at {trade:.2f}x pro forma book: ${per*trade/k:.2f} per current public share')
p(f'  Read against ${PX:.2f} today, and note the post-conversion dividend would be set on earnings, not waived.')

# ======================= 10. LIQUIDITY STRESS =======================
p('\n=== 10. Liquidity stress, quarterly ($m) ===')
cash = 453.106; avail_borrow = 2112.128   # 10-K: FHLB 1,424.1 + discount window 393.1 + fed funds 295.0
cd_q = 5255.579 / 4
for label, unins_out, cd_runoff, draw in [('moderate', 0.25, 0.10, 0.25), ('severe', 0.60, 0.20, 1.00)]:
    src = cash + avail_borrow; used = 0; line = []
    heloc_draw = (2664.985 / 5021.391 - 4529.873 / 10126.361) * 10126.361 * draw   # rise to 2009 utilization (53.1%)
    for q in range(1, 5):
        u = 857.8 * unins_out / 2 if q <= 2 else 0
        c = cd_q * cd_runoff
        h = heloc_draw / 4
        used += u + c + h
        line.append(f'Q{q}: out {u+c+h:.0f}, cumulative {used:.0f}, headroom {src-used:.0f}')
    p(f'{label} (uninsured {unins_out:.0%} out over 2q, CD non-renewal {cd_runoff:.0%}/q, HELOC utilization to 2009 x{draw}): ' + ' | '.join(line))

# ======================= 11. RATING GRID =======================
p('\n=== 11. Rating grid, buy price, fully converted value ===')
def ev_at(px, p_house, p_obj, ust=UST):
    spr = DPS / px * 100 - ust
    sc = [(0.15, price(3.29, ust)), (0.12, price(spr, ust + 1)), (p_house, price(5.65, ust)), (p_obj, BV)]
    divs = [DPS, DPS, DPS, 0.24]
    pbase = 1 - sum(x[0] for x in sc)
    e = pbase * ((px + DPS) / px - 1) + sum(pr * ((pp + d) / px - 1) for (pr, pp), d in zip(sc, divs))
    tgt = pbase * px + sum(pr * pp for pr, pp in sc)
    return e, tgt
hur = UST + 4
p(f'Hurdle {hur:.2f}%')
for ph in (0.05, 0.10, 0.15, 0.20, 0.25):
    p(f'house {ph:.0%}: ' + ' | '.join(f'{ev_at(PX, ph, po)[0]*100:.1f}' for po in (0, 0.02, 0.04, 0.06, 0.10, 0.15)))
e, t = ev_at(PX, 0.15, 0.04); p(f'central: EV {e*100:.1f}% target {t:.2f}')
for ph, po in ((0.15, 0.04), (0.10, 0.02)):
    lo, hi = 10.0, PX
    for _ in range(60):
        mid = (lo + hi) / 2
        if ev_at(mid, ph, po)[0] * 100 >= hur: lo = mid
        else: hi = mid
    p(f'buy price at house {ph:.0%} obj {po:.0%}: {lo:.2f}')
MHC = 227119132          # MHC shares, 10-K cover
COSTS = 0.02             # ASSUMPTION: offering costs
REINVEST = 0.04          # ASSUMPTION: pre-tax yield on new capital
PEER_B0, PEER_B1 = 0.18228865696127705, 0.08479319116051177   # from converted_peers.py
proceeds = MHC * PX * (1 - COSTS) / 1e6; E2 = 2006.359 + proceeds; fcbv = E2 / ALL_SH
p(f'Sell MHC stake at ${PX:.2f}: proceeds ${proceeds:,.0f}m, equity ${E2:,.0f}m, fully converted book ${fcbv:.2f}, P/FCBV {PX/fcbv:.2f}x')
inc = proceeds * REINVEST * (1 - 0.218)
for label, ni in (('FY2026 actual', 100.716), ('FY2027 base', base[0]['ni'])):
    roe = (ni + inc) / E2 * 100; pb = PEER_B0 + PEER_B1 * roe
    p(f'{label}: pro forma ROE {roe:.2f}%, peer line {pb:.2f}x, fair price ${pb*fcbv:.2f}, gap to price ${PX-pb*fcbv:.2f}')
os.makedirs(RESULTS, exist_ok=True)
with open(os.path.join(RESULTS, 'model_output.txt'), 'w') as f: f.write('\n'.join(OUT) + '\n')
