"""TFSL dividend yield minus the 10-year Treasury, month ends from Jan 2017 to 11 Dec 2026.
Prints the spread today, its median since mid-2022 and its 25th percentile since 2017,
and the price each would imply on the $1.27 dividend."""
import csv, os, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, '..', 'data', 'yield_vs_10y_monthly.csv'))))

DPS, PX, UST = 1.27, 14.21, 4.86     # dividend; close and 10-year par yield on 14 Dec 2026
now = DPS / PX * 100 - UST
mid22 = [float(r['spread_pp']) for r in rows if r['date'] >= '2022-06-30']
all17 = [float(r['spread_pp']) for r in rows]
med = st.median(mid22); q25 = st.quantiles(all17, n=4)[0]
price = lambda s: DPS / ((s + UST) / 100)
print(f'Yield {DPS/PX*100:.2f}%, spread today {now:.2f} points')
print(f'Median since mid-2022 ({len(mid22)} month ends): {med:.2f} points -> ${price(med):.2f}')
print(f'25th percentile since Jan 2017 ({len(all17)} month ends): {q25:.2f} points -> ${price(q25):.2f}')
