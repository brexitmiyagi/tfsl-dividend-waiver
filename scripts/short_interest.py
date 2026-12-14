"""TFSL short interest as a share of the public float (Exhibit 1), and what the position costs in dividends."""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, '..', 'data', 'short_interest_finra.csv'))))
PUBLIC_FLOAT = 53.264313e6        # shares not held by the MHC, 10-K cover
SHORT_NOV30 = 10_279_790          # FINRA, settlement 30 Nov 2026
SHORT_DEC15_25 = 4_722_969        # FINRA, settlement 15 Dec 2025
DPS = 1.27

print(f"{rows[0]['settlement_date']}: {rows[0]['short_interest_pct_of_public_float']}%  ->  {rows[-1]['settlement_date']}: {rows[-1]['short_interest_pct_of_public_float']}%")
print(f'Nov 30 position {SHORT_NOV30:,} shares = {SHORT_NOV30/PUBLIC_FLOAT:.1%} of the public float, {SHORT_NOV30/SHORT_DEC15_25:.2f}x a year earlier')
print(f'Dividends the shorts owe lenders at $1.27 a year: ${SHORT_NOV30*DPS/1e6:.1f} million')
