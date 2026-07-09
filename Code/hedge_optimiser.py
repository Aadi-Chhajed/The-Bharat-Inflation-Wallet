"""
hedge_optimiser.py
Section 3 (Equity Basket) + Section 4 (Back-test & Hedge Effectiveness).

Pipeline:
  1. Rebuild the Custom Housing-CPI inflation series (2018 = 100 base).
  2. Load monthly stock prices (cached; fetched via yfinance if cache missing).
  3. Optimise a 5-stock basket to maximise correlation with Custom CPI inflation,
     subject to a 25% single-stock cap.
  4. Back-test over 2019-2024 and report hedge-effectiveness metrics.

Outputs:
  optimal_weights_final.csv   (Table 3)
  hedge_metrics_final.csv     (Table 4)
  yearly_breakdown_final.csv  (Table 5)
  cumulative_final.csv        (Figure 2 data)
  optimised_hedge_final.png   (Figure 2)
"""

import os
import numpy as np
import pandas as pd
from scipy.optimize import minimize
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings("ignore")

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

# ============================================================
# HYPERPARAMETERS  (must match custom_cpi_index.py)
# ============================================================
CUSTOM_CPI_WEIGHTS = (0.70, 0.30)   # (RESIDEX, CPI Housing)
BASE_YEAR = 2018
BACKTEST_START, BACKTEST_END = 2019, 2024
MAX_WEIGHT = 0.25                   # voluntary single-stock cap
RISK_FREE = 0.065
PRICE_CACHE = "stock_prices_cache_monthly_40.csv"

# ---- Screened 5-stock basket (Section 3.2 / 3.3) ----
STOCKS = {
    "Oberoi Realty":       "OBEROIRLTY.NS",
    "LIC Housing Finance": "LICHSGFIN.NS",
    "HDFC Bank":           "HDFCBANK.NS",
    "Prestige Estates":    "PRESTIGE.NS",
    "Ambuja Cements":      "AMBUJACEM.NS",
}
SECTOR_MAP = {
    "Oberoi Realty":       "Real Estate",
    "LIC Housing Finance": "Housing Finance",
    "HDFC Bank":           "Housing Finance",
    "Prestige Estates":    "Real Estate",
    "Ambuja Cements":      "Cement",
}

# ============================================================
# 1. CUSTOM HOUSING-CPI INFLATION
# ============================================================
print("Building Custom Housing-CPI inflation series...")
cpi_annual = pd.read_csv("Housing_Annual_Average_2015_2024.csv")
residex_annual = pd.read_csv("RESIDEX_Annual.csv")

m = cpi_annual.merge(residex_annual, on="year", how="left")
m = m[m["year"] >= BASE_YEAR].sort_values("year")
cpi_base = m.loc[m["year"] == BASE_YEAR, "index"].iloc[0]
res_base = m.loc[m["year"] == BASE_YEAR, "residex_annual"].iloc[0]
m["cpi_rebased"] = m["index"] / cpi_base * 100
m["residex_rebased"] = m["residex_annual"] / res_base * 100
m["custom_cpi"] = (CUSTOM_CPI_WEIGHTS[0] * m["residex_rebased"] +
                   CUSTOM_CPI_WEIGHTS[1] * m["cpi_rebased"])
m["custom_cpi_inflation"] = m["custom_cpi"].pct_change() * 100

annual_cpi_inflation = m.set_index("year")["custom_cpi_inflation"].dropna()
print("CPI inflation:", annual_cpi_inflation.round(2).to_dict())

# ============================================================
# 2. STOCK PRICES  (cache, with yfinance fallback)
# ============================================================
if os.path.exists(PRICE_CACHE):
    print(f"\nLoading cached prices from {PRICE_CACHE}")
    df_prices = pd.read_csv(PRICE_CACHE, index_col=0, parse_dates=True)
else:
    print("\nCache not found - fetching monthly prices via yfinance...")
    import yfinance as yf
    raw = yf.download(list(STOCKS.values()), start="2015-01-01", end="2024-12-31",
                      interval="1mo", auto_adjust=True)["Close"]
    raw.columns = [k for k, v in STOCKS.items() for c in [v] if c in raw.columns]
    df_prices = raw
    df_prices.to_csv(PRICE_CACHE)

df_prices.index = pd.to_datetime(df_prices.index).tz_localize(None)
df_prices = df_prices[list(STOCKS.keys())]   # keep only the 5 basket names

# ---- Monthly -> annual returns (geometric) ----
df_returns = (df_prices.pct_change() * 100).dropna(how="all")
df_returns["year"] = df_returns.index.year
annual_stock_returns = {
    col: df_returns.groupby("year")[col].apply(lambda x: (1 + x / 100).prod() - 1) * 100
    for col in STOCKS
}
df_annual_returns = pd.DataFrame(annual_stock_returns)

# ---- Align to back-test window ----
years = [y for y in range(BACKTEST_START, BACKTEST_END + 1)]
df_annual_returns = df_annual_returns.loc[years]
target_annual = annual_cpi_inflation.loc[years]

# ============================================================
# 3. OPTIMISE  (maximise correlation, 25% single-stock cap)
# ============================================================
def negative_correlation(weights):
    basket = (df_annual_returns * weights).sum(axis=1)
    return -basket.corr(target_annual)

n = len(STOCKS)
bounds = [(0.0, MAX_WEIGHT)] * n
constraints = [{"type": "eq", "fun": lambda w: sum(w) - 1}]
result = minimize(negative_correlation, np.array([1 / n] * n),
                  method="SLSQP", bounds=bounds, constraints=constraints,
                  options={"maxiter": 5000, "ftol": 1e-12})
optimal_weights = result.x

# ============================================================
# 4. METRICS
# ============================================================
basket = (df_annual_returns * optimal_weights).sum(axis=1)
corr = basket.corr(target_annual)
beta = basket.cov(target_annual) / target_annual.var()
alpha = basket.mean() - beta * target_annual.mean()
r2 = corr ** 2
tracking_error = (basket - target_annual).std()
basket_return = basket.mean()
cpi_inflation = target_annual.mean()
info_ratio = (basket_return - cpi_inflation) / tracking_error
excess = basket - RISK_FREE * 100
sharpe = excess.mean() / basket.std()
cum_basket = (1 + basket / 100).cumprod()
max_drawdown = ((cum_basket.expanding().max() - cum_basket) /
                cum_basket.expanding().max()).max()

print("\n" + "=" * 60)
print(f"OPTIMISED HEDGE ({BACKTEST_START}-{BACKTEST_END}, {n} STOCKS)")
print("=" * 60)
print(f"Correlation      : {corr:.4f}")
print(f"Beta             : {beta:.4f}")
print(f"Alpha            : {alpha:.2f}%")
print(f"R-squared        : {r2:.4f}")
print(f"Tracking error   : {tracking_error:.2f}%")
print(f"Basket return    : {basket_return:.2f}%")
print(f"CPI inflation    : {cpi_inflation:.2f}%")
print(f"Information ratio: {info_ratio:.2f}")
print(f"Sharpe ratio     : {sharpe:.3f}")
print(f"Max drawdown     : {max_drawdown:.2%}")

# ============================================================
# 5. SAVE TABLES
# ============================================================
weights_df = pd.DataFrame({
    "stock": list(STOCKS.keys()),
    "weight": optimal_weights,
    "sector": [SECTOR_MAP[s] for s in STOCKS],
}).sort_values("weight", ascending=False)
weights_df.to_csv("optimal_weights_final.csv", index=False)
print("\nOptimal weights:")
print(weights_df.assign(weight=lambda d: (d["weight"] * 100).round(0)).to_string(index=False))

yearly = []
for yr in years:
    b, c = basket.loc[yr], target_annual.loc[yr]
    hr = b / c if c != 0 else np.nan
    if c < 0:
        comment = "Deflation"
    elif pd.isna(hr) or hr < 0.5:
        comment = "Hedge breakdown"
    elif hr < 0.8:
        comment = "Partial hedge"
    elif hr <= 1.2:
        comment = "Effective hedge"
    else:
        comment = "Over-hedged"
    yearly.append({"Year": yr, "CPI Inflation (%)": round(c, 2),
                   "Basket Return (%)": round(b, 2),
                   "Hedge Ratio": round(hr, 2), "Comment": comment})
df_yearly = pd.DataFrame(yearly)
df_yearly.to_csv("yearly_breakdown_final.csv", index=False)

pd.DataFrame({
    "Year": years,
    "basket_cumulative": (1 + basket / 100).cumprod() * 100,
    "cpi_cumulative": (1 + target_annual / 100).cumprod() * 100,
}).to_csv("cumulative_final.csv", index=False)

pd.DataFrame([{
    "correlation": corr, "beta": beta, "alpha": alpha, "r_squared": r2,
    "tracking_error_annual": tracking_error, "basket_annual_return": basket_return,
    "cpi_annual_inflation": cpi_inflation, "information_ratio": info_ratio,
    "sharpe_ratio": sharpe, "max_drawdown": max_drawdown,
    "num_stocks": n, "years": len(years),
}]).to_csv("hedge_metrics_final.csv", index=False)

print("\nYear-by-year breakdown:")
print(df_yearly.to_string(index=False))

# ============================================================
# 6. FIGURE 2  (Annual returns + Cumulative performance)
# ============================================================
basket_cum = (1 + basket / 100).cumprod() * 100
cpi_cum = (1 + target_annual / 100).cumprod() * 100

fig, (axL, axR) = plt.subplots(1, 2, figsize=(14, 5))

x = np.arange(len(years))
w = 0.38
axL.bar(x - w / 2, target_annual.values, w, label="CPI Inflation", color="tab:blue")
axL.bar(x + w / 2, basket.values, w, label="Basket Return", color="tab:orange")
axL.set_title("Annual Returns: Basket vs CPI")
axL.set_xlabel("Year"); axL.set_ylabel("Return (%)")
axL.set_xticks(x); axL.set_xticklabels(years)
axL.legend(loc="upper left"); axL.grid(True, axis="y", alpha=0.3)

axR.plot(years, basket_cum, marker="o", color="tab:blue", label="Optimised Basket")
axR.plot(years, cpi_cum, marker="s", color="tab:orange", label="Custom Housing CPI")
axR.set_title("Cumulative Performance: Basket vs CPI")
axR.set_xlabel("Year"); axR.set_ylabel("Cumulative Index (Base 100)")
axR.legend(loc="upper left"); axR.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("optimised_hedge_final.png", bbox_inches="tight", dpi=150)
print("\nSaved Figure 2: optimised_hedge_final.png")
