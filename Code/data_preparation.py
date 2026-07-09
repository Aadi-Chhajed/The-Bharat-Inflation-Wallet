"""
data_preparation.py
Fetches CPI Housing (2015-2024) from MoSPI API and processes NHB RESIDEX.
Saves cleaned CSV files for later use.
"""

import requests
import pandas as pd
import urllib3
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

urllib3.disable_warnings()

# ------------------------------------------------------------
# 1. Fetch CPI Housing (Combined, All India) via API
# ------------------------------------------------------------
URL = "https://api.mospi.gov.in/api/cpi/getCPIData"

session = requests.Session()
retry = Retry(total=5, connect=5, read=5, backoff_factor=2,
              status_forcelist=[429,500,502,503,504],
              allowed_methods=["GET"])
session.mount("https://", HTTPAdapter(max_retries=retry))

records = []
for year in range(2015, 2025):
    print(f"\n--- {year} ---")
    for month in range(1, 13):
        try:
            r = session.get(URL, params={
                "base_year": 2012,
                "level": "Group",
                "page": 1,
                "limit": 100,
                "isView": "table",
                "year": year,
                "month_code": month
            }, verify=False, timeout=60)
            r.raise_for_status()
            rows = r.json().get("data", [])
            for row in rows:
                if (row.get("group") == "Housing" and
                    row.get("state") == "All India" and
                    row.get("sector") == "Combined"):
                    idx = row.get("index")
                    if idx is not None:
                        records.append({
                            "year": row["year"],
                            "month": row["month"],
                            "index": float(idx),
                            "inflation": float(row["inflation"]) if row.get("inflation") else None
                        })
                    break
            time.sleep(0.1)
        except Exception as e:
            print(f"Error {year}-{month}: {e}")
            time.sleep(5)

df_cpi = pd.DataFrame(records)
month_order = {m:i for i,m in enumerate(["January","February","March","April","May","June",
                                         "July","August","September","October","November","December"],1)}
df_cpi["month_num"] = df_cpi["month"].map(month_order)
df_cpi = df_cpi.sort_values(["year","month_num"]).drop(columns="month_num")
df_cpi.to_csv("Housing_AllIndia_Combined_2015_2024.csv", index=False)
print(f"\nSaved CPI data: {len(df_cpi)} rows")

# Annual average CPI
annual_cpi = df_cpi.groupby("year")["index"].mean().reset_index()
annual_cpi.to_csv("Housing_Annual_Average_2015_2024.csv", index=False)

# ------------------------------------------------------------
# 2. Process NHB RESIDEX (Composite HPI for 50 Cities)
# ------------------------------------------------------------
residex_raw = pd.read_html(
    "Composite HPI for 50 Cities Data.xls"
)[0]
residex_raw["Quarter"] = pd.to_datetime(residex_raw["Quarter"], format="%b %Y")
residex_raw["year"] = residex_raw["Quarter"].dt.year
annual_residex = residex_raw.groupby("year")["HPI@Market Prices"].mean().reset_index()
annual_residex.columns = ["year", "residex_annual"]
annual_residex.to_csv("RESIDEX_Annual.csv", index=False)
print("Saved RESIDEX annual averages")