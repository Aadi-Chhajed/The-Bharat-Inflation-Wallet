"""
custom_cpi_index.py
Builds the Custom Housing-CPI Index (Section 2 of the report).

Blend:  Custom_CPI = 0.70 * NHB RESIDEX (rebased) + 0.30 * CPI Housing (rebased)
Base year: 2018 = 100.

Inputs  : Housing_Annual_Average_2015_2024.csv  (year, index)   -> CPI Housing group
          RESIDEX_Annual.csv                     (year, residex_annual)
Outputs : custom_cpi_annual.csv                  (Section 2.5 / Annexure C table)
          housing_inflation_comparison.png       (Figure 1)
"""

import os
import pandas as pd
import matplotlib.pyplot as plt

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

# ------------------------------------------------------------
# Hyperparameters (must match hedge_optimiser.py)
# ------------------------------------------------------------
CUSTOM_CPI_WEIGHTS = (0.70, 0.30)   # (RESIDEX, CPI Housing)
BASE_YEAR = 2018

# ------------------------------------------------------------
# 1. Load and merge the two housing measures
# ------------------------------------------------------------
cpi_annual = pd.read_csv("Housing_Annual_Average_2015_2024.csv")      # year, index
residex_annual = pd.read_csv("RESIDEX_Annual.csv")                    # year, residex_annual

df = cpi_annual.merge(residex_annual, on="year", how="left")
df = df[df["year"].between(BASE_YEAR, 2024)].sort_values("year").reset_index(drop=True)

# ------------------------------------------------------------
# 2. Rebase both series to BASE_YEAR = 100 and blend
# ------------------------------------------------------------
cpi_base = df.loc[df["year"] == BASE_YEAR, "index"].iloc[0]
res_base = df.loc[df["year"] == BASE_YEAR, "residex_annual"].iloc[0]

df["cpi_rebased"] = df["index"] / cpi_base * 100
df["residex_rebased"] = df["residex_annual"] / res_base * 100

df["custom_cpi"] = (CUSTOM_CPI_WEIGHTS[0] * df["residex_rebased"] +
                    CUSTOM_CPI_WEIGHTS[1] * df["cpi_rebased"])
df["custom_cpi_inflation"] = df["custom_cpi"].pct_change() * 100

# ------------------------------------------------------------
# 3. Save the Section 2.5 / Annexure C table
# ------------------------------------------------------------
out = df[["year", "custom_cpi", "custom_cpi_inflation"]].copy()
out.columns = ["Year", "Custom CPI (2018=100)", "Annual Inflation (%)"]
out["Custom CPI (2018=100)"] = out["Custom CPI (2018=100)"].round(2)
out["Annual Inflation (%)"] = out["Annual Inflation (%)"].round(2)
out.to_csv("custom_cpi_annual.csv", index=False)

print("Custom Housing-CPI Index (2018 = 100)")
print(out.to_string(index=False))
print("\nAverage Custom CPI inflation 2019-2024: "
      f"{df['custom_cpi_inflation'].dropna().mean():.2f}% per year")
print("Average official CPI-Housing inflation 2019-2024: "
      f"{(df['cpi_rebased'].pct_change().dropna() * 100).mean():.2f}% per year")

# ------------------------------------------------------------
# 4. Figure 1 - Housing Inflation Comparison (2018-2024)
# ------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 5))
ax.plot(df["year"], df["cpi_rebased"], marker="o", label="Official Housing CPI")
ax.plot(df["year"], df["residex_rebased"], marker="s", label="NHB RESIDEX")
ax.plot(df["year"], df["custom_cpi"], marker="^", label="Custom Housing CPI")
ax.set_title("Housing Inflation Measures")
ax.set_xlabel("Year")
ax.set_ylabel("Index (2018 = 100)")
ax.legend(loc="upper left")
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("housing_inflation_comparison.png", bbox_inches="tight", dpi=150)
print("\nSaved Figure 1: housing_inflation_comparison.png")
