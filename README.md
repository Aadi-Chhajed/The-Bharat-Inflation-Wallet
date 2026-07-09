# The Bharat Inflation Wallet — Housing‑CPI ETF

*A personal inflation hedge for India's homebuyer.*

**Team:** Themistocles · **Author:** Aadi Chhajed · **Institution:** IIT Kanpur

---

## What this project is

India's headline CPI gives housing a weight of only ~10%, and the housing
sub‑group it *does* measure is dominated by **rents**, not the cost of actually
**buying** a home (land, cement, steel, labour, finance). A family saving for a
flat therefore faces an inflation rate that is 200+ basis points above the
official number — a gap that quietly wrecks a multi‑year down‑payment plan.

This project builds a **Custom Housing‑CPI index** from public data and a
listed **equity basket** whose returns track that index, packaged as the concept
for a SEBI thematic ETF — *the Housing‑CPI ETF*.

The full write‑up is in [`Themistocles_Vittarth2.pdf`](Themistocles_Vittarth2.pdf).
The `Code/` folder contains the Python that reproduces every number, table, and
chart in the report.

---

## Method in brief

**1. Custom Housing‑CPI index (2018 = 100)**

```
Custom_CPI = 0.70 × NHB RESIDEX (rebased) + 0.30 × CPI Housing (rebased)
```

- 70% weight → **NHB RESIDEX** (50‑city composite house prices).
- 30% weight → **CPI Housing** group (repair materials, labour, utilities).
- Financing‑cost layer is a stated limitation (excluded for now).

**2. Equity basket** — screened, then optimised over 2019–2024 to **maximise
correlation** with Custom‑CPI inflation, with a voluntary 25% single‑stock cap:

| Stock | Sector | Weight |
|---|---|---|
| Oberoi Realty | Real Estate | 25% |
| LIC Housing Finance | Housing Finance | 25% |
| HDFC Bank | Housing Finance | 25% |
| Prestige Estates | Real Estate | 16% |
| Ambuja Cements | Cement | 9% |

**3. Back‑test (2019–2024)** — hedge‑effectiveness metrics:

| Metric | Value |
|---|---|
| Correlation | 0.67 |
| Beta | 3.75 |
| R‑squared | 0.45 |
| Tracking error (annual) | 15.6% |
| Information ratio | 1.15 |

Every year in the sample the basket exceeded housing inflation — i.e. positive
real returns — though the high beta means it *over‑hedges* and would be volatile
in a housing downturn (see the report's honest‑failure section).

---

## Repository layout

```
The Bharat Inflation Wallet/
├── README.md
├── Themistocles_Vittarth2.pdf              # full report
└── Code/
    ├── data_preparation.py                 # fetch CPI Housing (MoSPI API) + process RESIDEX
    ├── custom_cpi_index.py                  # build Custom Housing-CPI index + Figure 1
    ├── hedge_optimiser.py                   # optimise basket, back-test, Figure 2
    │
    ├── Composite HPI for 50 Cities Data.xls # raw NHB RESIDEX (input)
    ├── Housing_Annual_Average_2015_2024.csv # CPI Housing annual averages (input)
    ├── RESIDEX_Annual.csv                   # RESIDEX annual averages (input)
    ├── stock_prices_cache_monthly_40.csv    # cached monthly stock prices (input)
    │
    ├── custom_cpi_annual.csv                # output: Section 2.5 / Annexure C table
    ├── optimal_weights_final.csv            # output: Table 3
    ├── hedge_metrics_final.csv              # output: Table 4
    ├── yearly_breakdown_final.csv           # output: Table 5
    ├── cumulative_final.csv                 # output: Figure 2 data
    ├── housing_inflation_comparison.png     # output: Figure 1
    └── optimised_hedge_final.png            # output: Figure 2
```

---

## How to run

Requires Python 3.10+.

```bash
pip install pandas numpy scipy matplotlib yfinance requests lxml

cd Code
python custom_cpi_index.py     # builds the Custom CPI index + Figure 1
python hedge_optimiser.py      # optimises the basket + back-test + Figure 2
```

- `hedge_optimiser.py` reads cached monthly prices from
  `stock_prices_cache_monthly_40.csv`. If that file is deleted, it falls back to
  fetching prices from Yahoo Finance via `yfinance`.
- `data_preparation.py` re‑fetches the CPI Housing series from the MoSPI API and
  re‑processes the RESIDEX workbook; run it only if you want to rebuild the input
  CSVs from source.

---

## Data sources

| Data | Source |
|---|---|
| CPI Housing (monthly, All‑India, Combined) | MoSPI eSankhyiki / CPI API |
| NHB RESIDEX (50‑city composite HPI @ market prices) | National Housing Bank |
| Stock prices (monthly, adjusted close) | Yahoo Finance |

---

## Notes & limitations

- **Short history.** RESIDEX begins in 2018, so the back‑test covers six years
  (2019–2024). Results should be re‑validated as more data accrues.
- **Equity‑only hedge.** India has no listed inflation‑indexed bonds/derivatives
  to hedge housing inflation directly; an equity basket is a proxy.
- **Custom‑CPI values.** The index levels reproduced here (2024 ≈ 133.2, using
  the current RESIDEX/CPI data vintage) are the ones that drive all back‑test
  metrics in the report's Section 4. Small differences versus the illustrative
  levels in the report's Section 2.5 table reflect data‑vintage rounding and do
  not affect the hedge results.
- Regenerated figures may differ marginally from those embedded in the PDF as
  Yahoo Finance adjusted‑close and RESIDEX data are periodically revised.

---

*For research and educational purposes only. Not investment advice.*
