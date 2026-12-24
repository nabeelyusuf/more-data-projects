"""Step 1: clean and join the three sources into one council x month table.

Usage: python prepare.py <project_dir>
Reads raw/pipr.xlsx, raw/hpi.csv, raw/boe.csv; writes work/panel.csv, work/rates.csv.
"""
import sys
from pathlib import Path

import pandas as pd

root = Path(sys.argv[1])
raw, work = root / "raw", root / "work"
work.mkdir(exist_ok=True)

START = "2019-01-01"

# ---- Bank of England quoted rates (month-end, % a year) ----
boe = pd.read_csv(raw / "boe.csv")
boe["month"] = pd.to_datetime(boe["DATE"], format="%d %b %Y").dt.to_period("M").dt.to_timestamp()
rates = boe.rename(columns={
    "IUMBV34": "fix2_75", "IUMBV42": "fix5_75", "IUMB482": "fix2_90",
    "IUM2WTL": "fix2_95", "IUM5WTL": "fix5_95", "IUMZICR": "fix2_85", "IUMZICQ": "fix2_60",
})[["month", "fix2_60", "fix2_75", "fix2_85", "fix2_90", "fix2_95", "fix5_75", "fix5_95"]]
rates = rates[rates.month >= START]
print("BoE months", rates.month.min().date(), "to", rates.month.max().date(), len(rates), "rows; nulls", int(rates.isna().sum().sum()))
rates.to_csv(work / "rates.csv", index=False, date_format="%Y-%m-%d")

# ---- ONS PIPR (rents, £ per month) ----
p = pd.read_excel(raw / "pipr.xlsx", sheet_name="Table 1", header=2, engine="openpyxl")
print("PIPR raw rows", len(p))
keep = {
    "Time period": "month", "Area code": "code", "Area name": "name", "Region or country name": "region",
    "Rental price": "rent_all", "Rental price detached": "rent_det", "Rental price semidetached": "rent_semi",
    "Rental price terraced": "rent_terr", "Rental price flat maisonette": "rent_flat",
    "Rental price one bed": "rent_1b", "Rental price two bed": "rent_2b", "Rental price three bed": "rent_3b",
}
p = p[list(keep)].rename(columns=keep)
p["month"] = pd.to_datetime(p["month"])
for c in [c for c in p.columns if c.startswith("rent_")]:
    p[c] = pd.to_numeric(p[c], errors="coerce")  # [x] -> NaN
p = p[p.month >= START]

# ---- UK HPI (prices, £) ----
h = pd.read_csv(raw / "hpi.csv", usecols=[
    "Date", "AreaCode", "RegionName", "AveragePrice", "DetachedPrice", "SemiDetachedPrice",
    "TerracedPrice", "FlatPrice", "FTBPrice", "SalesVolume"])
print("HPI raw rows", len(h))
h["month"] = pd.to_datetime(h["Date"], dayfirst=True)
h = h[h.month >= START].rename(columns={
    "AreaCode": "code", "RegionName": "hpi_name", "AveragePrice": "price_all", "DetachedPrice": "price_det",
    "SemiDetachedPrice": "price_semi", "TerracedPrice": "price_terr", "FlatPrice": "price_flat",
    "FTBPrice": "price_ftb", "SalesVolume": "sales"}).drop(columns="Date")

# ---- geography: councils in England and Wales, regions, countries ----
LA = ("E06", "E07", "E08", "E09", "W06")
def level(code):
    if code[:3] in LA:
        return "council"
    if code[:3] == "E12":
        return "region"
    if code[:3] in ("E92", "W92", "S92", "K03"):
        return "country"
    return None

p["level"] = p.code.map(level)
p = p[p.level.notna()]
panel = p.merge(h, on=["code", "month"], how="inner")
panel = panel[panel.month <= h.month.max()]
lat = panel.month.max()
print("joined months", panel.month.min().date(), "to", lat.date())
n_la = panel[(panel.month == lat) & (panel.level == "council")].code.nunique()
print("councils matched in latest month", n_la)
# Wales region field for Welsh councils is the country
panel.loc[panel.code.str.startswith("W06"), "region"] = "Wales"
panel = panel.merge(rates, on="month", how="left")
assert panel.fix2_90.notna().all()
missing = panel[panel.level == "council"][["rent_all", "price_all", "rent_flat", "price_flat", "rent_terr", "price_terr"]].isna().sum()
print("missing values (council rows):", missing.to_dict())
panel.to_csv(work / "panel.csv", index=False, date_format="%Y-%m-%d")
print("panel rows", len(panel))
