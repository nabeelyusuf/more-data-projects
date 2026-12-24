"""Step 2: monthly mortgage vs monthly rent for every council, and the numbers the page uses.

Usage: python analysis.py <project_dir> <site_data_dir> <tableau_data_dir>

Base case (stated on the page):
  * price = UK HPI average price for that property type in that council and month
  * rent  = ONS PIPR average monthly private rent for the same property type, council and month
  * 10% deposit, so the loan is 90% of the price
  * rate  = Bank of England quoted 2-year fixed rate at 90% LTV (series IUMB482) for that month
  * 25-year capital-and-interest (repayment) mortgage
Buying "beats" renting when the monthly repayment is below the monthly rent.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

root, site, tab = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
site.mkdir(parents=True, exist_ok=True)
tab.mkdir(parents=True, exist_ok=True)

d = pd.read_csv(root / "work" / "panel.csv", parse_dates=["month"])
rates = pd.read_csv(root / "work" / "rates.csv", parse_dates=["month"])
LATEST = d.month.max()
BEFORE = pd.Timestamp("2021-12-01")   # last month of cheap fixes; the Bank began raising on 16 Dec 2021
LOW26 = pd.Timestamp("2026-02-01")    # the 2026 low point before quoted rates jumped again
DEP, TERM, RATE = 0.10, 25, "fix2_90"
TYPES = {"flat": "Flat or maisonette", "terr": "Terraced house", "semi": "Semi-detached house"}


def pmt(principal, annual_pct, years):
    r = np.asarray(annual_pct, dtype=float) / 1200.0
    n = years * 12
    return principal * r / (1 - (1 + r) ** -n)


def breakeven_rate(price, rent, dep=DEP, years=TERM):
    """Interest rate (% a year) at which the monthly repayment equals the rent. Bisection; nan if below 0.05%."""
    loan = price * (1 - dep)
    lo, hi = np.full(len(price), 0.05), np.full(len(price), 25.0)
    if np.any(pmt(loan, lo, years) > rent):
        pass
    for _ in range(60):
        mid = (lo + hi) / 2
        too_dear = pmt(loan, mid, years) > rent
        hi = np.where(too_dear, mid, hi)
        lo = np.where(too_dear, lo, mid)
    out = (lo + hi) / 2
    out[pmt(loan, np.full(len(price), 0.05), years) > rent] = np.nan
    return out


for t in TYPES:
    d[f"mort_{t}"] = pmt(d[f"price_{t}"] * (1 - DEP), d[RATE], TERM)
    d[f"gap_{t}"] = d[f"rent_{t}"] - d[f"mort_{t}"]          # positive = buying is cheaper each month
    d[f"buy_{t}"] = (d[f"gap_{t}"] > 0).astype(int)
d["deposit_ftb"] = d.price_ftb * DEP

c = d[d.level == "council"].copy()
N = c[c.month == LATEST].code.nunique()

# ---------- monthly series: councils where buying beats renting ----------
ser = c.groupby("month")[[f"buy_{t}" for t in TYPES]].sum().reset_index()
ser = ser.merge(rates, on="month", how="left")
ser["councils"] = N
ser.to_csv(site / "series.csv", index=False, date_format="%Y-%m")

def cnt(month, t):
    return int(ser.loc[ser.month == month, f"buy_{t}"].iloc[0])

# ---------- latest month, one row per council ----------
L = c[c.month == LATEST].copy()
for t in TYPES:
    L[f"be_{t}"] = breakeven_rate(L[f"price_{t}"].values, L[f"rent_{t}"].values)
B = c[c.month == BEFORE].set_index("code")
for t in TYPES:
    L[f"gap_{t}_2021"] = L.code.map(B[f"gap_{t}"])
latest_cols = ["code", "name", "region", "price_flat", "rent_flat", "mort_flat", "gap_flat", "be_flat",
               "price_terr", "rent_terr", "mort_terr", "gap_terr", "be_terr",
               "price_semi", "rent_semi", "mort_semi", "gap_semi", "be_semi",
               "gap_flat_2021", "gap_terr_2021", "gap_semi_2021", "price_ftb", "deposit_ftb"]
Lout = L[latest_cols].copy()
for col in Lout.columns:
    if col.startswith(("price", "rent", "mort", "gap", "deposit")):
        Lout[col] = Lout[col].round(0).astype(int)
    elif col.startswith("be_"):
        Lout[col] = Lout[col].round(2)
Lout.sort_values("gap_terr", ascending=False).to_csv(site / "councils_latest.csv", index=False)

# ---------- regions (counts of councils, medians) ----------
reg = L.groupby("region").agg(
    councils=("code", "size"),
    buy_flat=("buy_flat", "sum"), buy_terr=("buy_terr", "sum"), buy_semi=("buy_semi", "sum"),
    med_gap_flat=("gap_flat", "median"), med_gap_terr=("gap_terr", "median"),
    med_deposit_ftb=("deposit_ftb", "median"), med_rent_terr=("rent_terr", "median"),
).reset_index()
reg2021 = c[c.month == BEFORE].groupby("region")[["buy_flat", "buy_terr"]].sum().add_suffix("_2021").reset_index()
reg = reg.merge(reg2021, on="region")
for col in ["med_gap_flat", "med_gap_terr", "med_deposit_ftb", "med_rent_terr"]:
    reg[col] = reg[col].round(0).astype(int)
reg.sort_values("med_gap_terr", ascending=False).to_csv(site / "regions.csv", index=False)

# ---------- what moved: rents vs prices vs the rate, Dec 2021 -> latest (council medians) ----------
def med(month, col):
    return float(c.loc[c.month == month, col].median())

moves = {}
for t in TYPES:
    moves[t] = {
        "rent_change": med(LATEST, f"rent_{t}") / med(BEFORE, f"rent_{t}") - 1,
        "price_change": med(LATEST, f"price_{t}") / med(BEFORE, f"price_{t}") - 1,
        "mort_change": med(LATEST, f"mort_{t}") / med(BEFORE, f"mort_{t}") - 1,
        "med_rent_before": med(BEFORE, f"rent_{t}"), "med_rent_latest": med(LATEST, f"rent_{t}"),
        "med_mort_before": med(BEFORE, f"mort_{t}"), "med_mort_latest": med(LATEST, f"mort_{t}"),
        "med_price_latest": med(LATEST, f"price_{t}"),
    }
r_before = float(rates.loc[rates.month == BEFORE, RATE].iloc[0])
r_latest = float(rates.loc[rates.month == LATEST, RATE].iloc[0])
r_low26 = float(rates.loc[rates.month == LOW26, RATE].iloc[0])
pay_factor = float(pmt(1.0, r_latest, TERM) / pmt(1.0, r_before, TERM) - 1)

# ---------- break-even distribution and "what if rates fall" ----------
whatif = {}
for t in TYPES:
    be = L[f"be_{t}"].values
    whatif[t] = {f"{x:.2f}": int(np.nansum(be > x)) for x in np.arange(3.0, 6.51, 0.25)}
    whatif[t]["median_be"] = float(np.nanmedian(be))

# ---------- deposits ----------
dep = {
    "median_deposit_ftb": float(L.deposit_ftb.median()),
    "min_deposit_ftb": float(L.deposit_ftb.min()), "min_deposit_ftb_name": L.loc[L.deposit_ftb.idxmin(), "name"],
    "max_deposit_ftb": float(L.deposit_ftb.max()), "max_deposit_ftb_name": L.loc[L.deposit_ftb.idxmax(), "name"],
    "median_deposit_terr": float((L.price_terr * DEP).median()),
    "median_deposit_flat": float((L.price_flat * DEP).median()),
    "median_months_rent_terr": float((L.price_terr * DEP / L.rent_terr).median()),
    "median_deposit_ftb_2021": float(c.loc[c.month == BEFORE, "deposit_ftb"].median()),
}

# where terraced buying wins now, and its headroom
winners_terr = L[L.buy_terr == 1].sort_values("gap_terr", ascending=False)
flat_margin = {
    "flat_wins": int(L.buy_flat.sum()),
    "flat_wins_over_100": int((L.gap_flat > 100).sum()),
    "flat_wins_over_150": int((L.gap_flat > 150).sum()),
    "median_flat_gap_among_wins": float(L.loc[L.buy_flat == 1, "gap_flat"].median()),
}

# sensitivity: deposit x term (latest month), and interest-only cost
SENS_RATE = {0.05: "fix2_95", 0.10: "fix2_90", 0.25: "fix2_75"}
sens = []
for dp, rc in SENS_RATE.items():
    for yrs in (25, 30, 35):
        row = {"deposit": dp, "term": yrs, "rate": float(L[rc].iloc[0])}
        for t in TYPES:
            row[t] = int((pmt(L[f"price_{t}"] * (1 - dp), L[rc], yrs) < L[f"rent_{t}"]).sum())
        sens.append(row)
interest_only = {t: int((L[f"price_{t}"] * (1 - DEP) * L[RATE] / 1200 < L[f"rent_{t}"]).sum()) for t in TYPES}
pd.DataFrame(sens).to_csv(site / "sensitivity.csv", index=False)

# Scotland and GB-level context (country rows)
ctry = d[(d.level == "country") & (d.month == LATEST)][["code", "name"] + [f"gap_{t}" for t in TYPES]]

H = {
    "latest": LATEST.strftime("%Y-%m"), "before": BEFORE.strftime("%Y-%m"), "low26": LOW26.strftime("%Y-%m"),
    "councils": N, "deposit": DEP, "term": TERM, "rate_series": "IUMB482",
    "rate_before": r_before, "rate_latest": r_latest, "rate_low26": r_low26,
    "rate_peak": float(rates.loc[rates.month <= LATEST, RATE].max()),
    "rate_peak_month": rates.loc[rates.loc[rates.month <= LATEST, RATE].idxmax(), "month"].strftime("%Y-%m"),
    "pay_factor": pay_factor,
    "counts": {t: {"latest": cnt(LATEST, t), "before": cnt(BEFORE, t), "low26": cnt(LOW26, t),
                   "min": int(ser[f"buy_{t}"].min()),
                   "min_month": ser.loc[ser[f"buy_{t}"].idxmin(), "month"].strftime("%Y-%m"),
                   "max": int(ser[f"buy_{t}"].max()),
                   "max_month": ser.loc[ser[f"buy_{t}"].idxmax(), "month"].strftime("%Y-%m")} for t in TYPES},
    "moves": moves, "whatif": whatif, "deposit_stats": dep, "flat_margin": flat_margin,
    "terr_winners": winners_terr[["name", "region", "gap_terr", "price_terr", "rent_terr", "be_terr"]].round(2).to_dict("records"),
    "countries": ctry.round(0).to_dict("records"),
    "sensitivity": sens, "interest_only": interest_only,
}
(site / "headline.json").write_text(json.dumps(H, indent=1, default=float))

# ---------- compact panel for the in-page calculator (councils, regions, countries) ----------
ents = []
for code, g in d.sort_values("month").groupby("code"):
    g = g.set_index("month")
    e = {"code": code, "name": g.name.iloc[0], "level": g.level.iloc[0], "region": g.region.iloc[0]}
    for t in TYPES:
        e["p_" + t] = g[f"price_{t}"].round(-2).astype(int).tolist()
        e["r_" + t] = g[f"rent_{t}"].round(0).astype(int).tolist()
    e["p_ftb"] = g.price_ftb.round(-2).astype(int).tolist()
    ents.append(e)
months = sorted(d.month.unique())
R = rates[rates.month <= LATEST]
panel = {"months": [pd.Timestamp(m).strftime("%Y-%m") for m in months],
         "rates": {k: R[k].tolist() for k in ["fix2_75", "fix2_90", "fix2_95", "fix5_75", "fix5_95"]},
         "entities": ents}
assert len(R) == len(months)
(site / "panel.json").write_text(json.dumps(panel, separators=(",", ":")))

# ---------- Tableau / Power BI tables ----------
long = []
for t, label in TYPES.items():
    x = c[["month", "code", "name", "region", f"price_{t}", f"rent_{t}", f"mort_{t}", RATE]].copy()
    x.columns = ["month", "code", "council", "region", "price", "rent", "mortgage", "rate"]
    x["home_type"] = label
    long.append(x)
long = pd.concat(long)
long["price"] = long.price.round(0).astype(int)
long["rent"] = long.rent.round(0).astype(int)
long["mortgage"] = long.mortgage.round(2)
long["month"] = long.month.dt.strftime("%Y-%m-%d")
long.to_csv(tab / "rentbuy_monthly.csv", index=False)
latest_long = []
for t, label in TYPES.items():
    x = L[["code", "name", "region", f"price_{t}", f"rent_{t}", f"mort_{t}", f"be_{t}", f"gap_{t}_2021", "price_ftb"]].copy()
    x.columns = ["code", "council", "region", "price", "rent", "mortgage", "breakeven_rate", "gap_2021", "price_ftb"]
    x["home_type"] = label
    latest_long.append(x)
latest_long = pd.concat(latest_long)
for col in ["price", "rent", "price_ftb"]:
    latest_long[col] = latest_long[col].round(0).astype(int)
latest_long["mortgage"] = latest_long.mortgage.round(2)
latest_long["gap_2021"] = latest_long.gap_2021.round(2)
latest_long["breakeven_rate"] = latest_long.breakeven_rate.round(2)
latest_long.to_csv(tab / "rentbuy_latest.csv", index=False)
rates[rates.month <= LATEST].assign(month=lambda r: r.month.dt.strftime("%Y-%m-%d")).to_csv(tab / "rentbuy_rates.csv", index=False)

# ---------- print the headline numbers for checking ----------
print("latest", H["latest"], "councils", N, "rate", r_before, "->", r_latest, "(peak", H["rate_peak"], H["rate_peak_month"], ") payment per £ +%.1f%%" % (pay_factor * 100))
for t in TYPES:
    k = H["counts"][t]
    print(f"{t:5s} buy wins: Dec21 {k['before']:3d}  Feb26 {k['low26']:3d}  latest {k['latest']:3d}  min {k['min']} ({k['min_month']}) max {k['max']} ({k['max_month']})"
          f" | rent {moves[t]['rent_change']:+.1%} price {moves[t]['price_change']:+.1%} mortgage {moves[t]['mort_change']:+.1%} | median break-even {whatif[t]['median_be']:.2f}%")
print("what-if terr", whatif["terr"])
print("what-if flat", whatif["flat"])
print("deposits", {k: (round(v) if isinstance(v, float) else v) for k, v in dep.items()})
print("flat margin", flat_margin)
print("terr winners", [(w["name"], round(w["gap_terr"])) for w in H["terr_winners"]])
print("countries", H["countries"])
print("sensitivity", sens)
print("interest only", interest_only)
print(reg.to_string())
print("files:", sorted(p.name + f" {p.stat().st_size//1024}KB" for p in site.iterdir()))
