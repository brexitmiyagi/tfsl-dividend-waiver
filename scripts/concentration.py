"""Home equity lines and loans against Tier 1 capital plus the loan loss allowance.
Third Federal Savings and Loan (FDIC cert 30012), September 30 each year, from FDIC call reports.
Also ranks it among every FDIC savings institution (classes SB and SL) at 30 Sep 2026."""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')

hist = {r['sep30']: r for r in csv.DictReader(open(os.path.join(DATA, 'heloc_concentration_fdic.csv')))}
for y in ('2009', '2026'):
    r = hist[y]
    print(f"{y}: committed {float(r['committed_pct_t1_allll']):.0f}%, drawn {float(r['drawn_pct_t1_allll']):.0f}% of Tier 1 + allowance")

thr = list(csv.DictReader(open(os.path.join(DATA, 'home_equity_vs_capital_thrifts_20260930.csv'))))
print(f'\nSavings institutions in the cross-section: {len(thr)}')
for col in ('committed_pct_t1_allll', 'drawn_pct_t1_allll'):
    top = max(thr, key=lambda r: float(r[col]))
    print(f'Highest {col}: {top["name"]} ({float(top[col]):.0f}%)')

big = list(csv.DictReader(open(os.path.join(DATA, 'thrifts_over_3bn_20260930.csv'))))
big.sort(key=lambda r: -float(r['committed_pct']))
print(f'\nOver $3bn in assets: {len(big)}. First {big[0]["name"]} {float(big[0]["committed_pct"]):.0f}%, '
      f'next {big[1]["name"]} {float(big[1]["committed_pct"]):.0f}% '
      f'({float(big[1]["committed_pct"])/float(big[0]["committed_pct"]):.0%} of Third Federal)')
