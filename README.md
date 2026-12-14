# tfsl-dividend-waiver

Data and code behind my Seeking Alpha piece on TFS Financial (TFSL), December 2026, "TFS Financial: Shorts Doubled Up, The 8.9% Dividend Still Holds". HOLD, 12-month target $13.64.

The short version. TFSL pays $1.27 a share, but only to the 19% public float, because the mutual holding company that owns the other 81% waives its cut every quarter. I wanted to know what has to go wrong for that to stop, so I rebuilt the pieces myself from the filings, the FDIC call reports and the Fed docket. Everything in the article that comes out of my own math is printed by one of the scripts here.

## How to run it

Python 3, standard library only. Nothing to install.

```
python scripts/tfsl_model.py
python scripts/concentration.py
python scripts/converted_peers.py
python scripts/yield_spread.py
python scripts/short_interest.py
```

You can run them from any folder. Each script finds the data folder by itself, and tfsl_model.py writes its output to results/model_output.txt. The other results files are what each script printed on my run on 15 December 2026.

## What each script backs up

scripts/tfsl_model.py is the main one. It gives the 1.9x coverage of the public dividend, the fiscal 2027 EPS near $0.46, the 2.1x to 1.7x range for CDs renewing at 4.00% to 4.60%, the loss model calibrated to Third Federal's actual 8.49% home equity losses in 2008 to 2012, the $228 million to $250 million cost of a repeat of 2006 to 2012 house prices, coverage of about 0.2x in fiscal 2028 in that case, Tier 1 leverage staying above 9%, the waiver's value over ten years ($4.79 to $5.23 a share), the second-step range of $13.69 to $25.06, the scenario value behind the $13.64 target and 4.7% expected return, the HOLD/SELL grid in Exhibit 4, the buy level near $12.90, and the fully converted numbers (0.77x book, fair value $9.40 to $10.22).

scripts/concentration.py gives 616% committed and 307% drawn home equity against Tier 1 capital plus the allowance in 2026, against 387% and 217% in 2009, the first-place rank among 242 US savings institutions, and the 198% runner-up among the 22 with over $3 billion in assets.

scripts/converted_peers.py gives the peer line (P/B = 0.182 + 0.0848 x ROE, R-squared 0.53) and the "about 50% above" in Exhibit 3.

scripts/yield_spread.py gives the 4.08 point spread over the 10-year, the 4.27 median since mid-2022 and the 3.29 point 25th percentile since 2017 that the bull case uses.

scripts/short_interest.py gives the 19.3% of the float, the "more than doubled" (2.18x) and the $13.1 million a year the shorts pay out in dividends.

## Sources

TFSL 10-K for fiscal 2026: https://www.sec.gov/Archives/edgar/data/1381668/000138166826000050/tfsl-20260930.htm

TFSL 10-Q for the June 2026 quarter: https://www.sec.gov/Archives/edgar/data/1381668/000138166826000039/tfsl-20260630.htm

TFSL fiscal 2026 results 8-K exhibits: https://www.sec.gov/Archives/edgar/data/1381668/000138166826000045/tfslfy26sept8kexhibits.htm

TFSL 10-K for fiscal 2010 (the 2010 dividend suspension): https://www.sec.gov/Archives/edgar/data/1381668/000119312510268786/d10k.htm

FDIC call reports, Third Federal Savings and Loan, cert 30012: https://banks.data.fdic.gov/bankfind-suite/bankfind/details/30012

Fed proposal on MHC dividend waivers, 91 FR 49490: https://www.govinfo.gov/content/pkg/FR-2026-08-04/pdf/2026-15774.pdf

Comments on the proposal: https://www.federalreserve.gov/apps/proposals/FR-2026-0027-01/comments

12 U.S.C. 1467a: https://www.govinfo.gov/content/pkg/USCODE-2023-title12/html/USCODE-2023-title12-chap12-sec1467a.htm

FHFA state house price indexes via FRED: https://fred.stlouisfed.org/series/FLSTHPI

FINRA short interest: https://www.finra.org/finra-data/browse-catalog/equity-short-interest/data

Treasury par yield curve: https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve

## Things to be careful with

The concentration ratio is a proxy. The 2010 memorandum talked about home equity "relative to regulatory Tier 1 Core Capital plus the allowance for loan losses" but the regulator never published the exact formula, so I built the closest thing the call reports allow.

The two odds that drive the rating, 15% a year for a housing stress and 4% for a regulator objecting to the waiver, are my judgment. They are not data. That's why Exhibit 4 shows the whole grid.

The loss bands (probability of default and loss given default by loan-to-value) are my assumptions, calibrated so the model reproduces 2008 to 2012. Three distribution shapes give $228 million to $250 million, which is the honest range.

CD renewal at 4.30% is the input I trust least. Third Federal's own offers ran 4.00% to 4.65% on 14 December.

The fully converted valuation assumes the MHC stake sells at today's price less 2% costs and the money earns 4% before tax. Peer prices are the 11 December closes.

The target moves with the price, because the base case holds today's spread over Treasuries. On a different day you get a different target from the same model.

Short interest borrow fees aren't published anywhere I could find, so the $13.1 million is dividends only.

## Corrections

None so far.
