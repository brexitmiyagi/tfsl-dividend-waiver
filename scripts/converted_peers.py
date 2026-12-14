"""Price to book against return on equity for 11 converted thrifts (no MHCs).
TTM net income over equity at 30 Sep 2026 from SEC XBRL; prices are Nasdaq closes on 11 Dec 2026.
Prints the fit behind Exhibit 3 and the peer-line multiple at TFSL's pro forma return."""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, '..', 'data', 'converted_thrift_peers_20261211.csv'))))

def fit(xs, ys):
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    b1 = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    b0 = my - b1 * mx
    ss_res = sum((y - b0 - b1 * x) ** 2 for x, y in zip(xs, ys)); ss_tot = sum((y - my) ** 2 for y in ys)
    return b0, b1, 1 - ss_res / ss_tot

for r in rows:
    print(f"{r['ticker']:5s} P/B {float(r['price_to_book']):.2f}  ROE {float(r['roe_pct']):.1f}%")
b0, b1, r2 = fit([float(r['roe_pct']) for r in rows], [float(r['price_to_book']) for r in rows])
print(f'\nP/B = {b0:.3f} + {b1:.4f} x ROE, R-squared {r2:.2f}')
t0, t1, tr2 = fit([float(r['rotce_pct']) for r in rows], [float(r['price_to_tangible_book']) for r in rows])
print(f'P/TBV = {t0:.3f} + {t1:.4f} x ROTCE, R-squared {tr2:.2f}')

# TFSL fully converted, see tfsl_model.py section 11 for the same math with the FY2027 base
PX = 14.21                 # Nasdaq close 14 Dec 2026
roe = 3.86                 # pro forma FY2026 ROE with the MHC stake sold at PX
fcbv = 18.44               # fully converted book per share at PX
pb = b0 + b1 * roe
print(f'\nTFSL fully converted: P/FCBV {PX/fcbv:.2f}x vs peer line {pb:.2f}x at {roe}% ROE ({(PX/fcbv)/pb-1:+.0%})')
