"""Synthetic but realistic UK personal-finance ledger, May 2025 - Oct 2026.
Story: habits run unchecked until a budget audit on 1 Feb 2026, then change.
Every amount is generated; prices are modelled on real UK 2025-26 prices."""
import numpy as np, pandas as pd, datetime as dt

rng = np.random.default_rng(42)
START, END, AUDIT = dt.date(2025, 5, 1), dt.date(2026, 10, 31), dt.date(2026, 2, 1)
rows = []


def add(d, hh, mm, merchant, cat, sub, amt, method):
    rows.append(dict(date=d, time=f"{int(hh):02d}:{int(mm):02d}", merchant=merchant, category=cat,
                     subcategory=sub, amount=round(float(amt), 2), method=method))


days = [START + dt.timedelta(i) for i in range((END - START).days + 1)]
bank_hols = {dt.date(2025, 5, 5), dt.date(2025, 5, 26), dt.date(2025, 8, 25), dt.date(2025, 12, 25),
             dt.date(2025, 12, 26), dt.date(2026, 1, 1), dt.date(2026, 4, 3), dt.date(2026, 4, 6),
             dt.date(2026, 5, 4), dt.date(2026, 5, 25), dt.date(2026, 8, 31)}
leave = set()
for a, b in [(dt.date(2025, 8, 11), dt.date(2025, 8, 15)), (dt.date(2025, 12, 22), dt.date(2026, 1, 2)),
             (dt.date(2026, 4, 7), dt.date(2026, 4, 10)), (dt.date(2026, 8, 17), dt.date(2026, 8, 21))]:
    leave |= {a + dt.timedelta(i) for i in range((b - a).days + 1)}


def workday(d): return d.weekday() < 5 and d not in bank_hols and d not in leave
def office(d): return workday(d) and d.weekday() in (0, 1, 3)   # hybrid: Mon, Tue, Thu in the office


def payday(y, m):
    d = dt.date(y, m, 28)
    while d.weekday() >= 5:
        d -= dt.timedelta(1)
    return d


def months():
    y, m = START.year, START.month
    while (y, m) <= (END.year, END.month):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


# ---------- income, fixed bills, saving ----------
for y, m in months():
    pday = payday(y, m)
    net = 2931.64 if (y, m) < (2026, 4) else 3046.18          # April 2026 pay rise
    add(pday, 6, 1, "ACME LOGISTICS LTD SALARY", "Income", "Salary", net, "Bank transfer")
    add(dt.date(y, m, 1), 7, 0, "Northfield Lettings (rent)", "Housing", "Rent", -975.00, "Standing order")
    if m not in (2, 3):                                        # council tax: 10 instalments, Apr-Jan
        add(dt.date(y, m, 1), 7, 5, "Manchester City Council", "Housing", "Council tax",
            -142.00 if (y, m) < (2026, 4) else -149.00, "Direct debit")
    elec = {1: 96, 2: 92, 3: 84, 4: 72, 5: 61, 6: 55, 7: 52, 8: 52, 9: 58, 10: 71, 11: 84, 12: 94}[m] + rng.normal(0, 3)
    add(dt.date(y, m, 3), 7, 10, "Octopus Energy", "Bills", "Electricity", -elec, "Direct debit")
    add(dt.date(y, m, 12), 7, 12, "Community Fibre", "Bills", "Broadband", -25.00, "Direct debit")
    add(dt.date(y, m, 15), 7, 14, "EE Limited", "Bills", "Phone",
        -32.00 if (y, m) < (2026, 3) else -14.00, "Direct debit")   # SIM-only switch after the audit
    add(dt.date(y, m, 20), 7, 16, "United Utilities", "Bills", "Water", -38.40, "Direct debit")
    if (y, m) >= (2026, 2):
        add(pday, 6, 5, "Transfer to Easy Saver", "Savings", "Auto-save",
            -(450 if (y, m) < (2026, 4) else 600), "Bank transfer")
    elif rng.random() < 0.45:
        add(pday + dt.timedelta(2), 20, 14, "Transfer to Easy Saver", "Savings", "Manual save",
            -float(rng.choice([50, 100, 100, 150])), "Bank transfer")

# ---------- 25 subscriptions (14 cancelled at the audit) ----------
subs = [  # name, price, billing day, cancelled at audit
    ("Netflix", 12.99, 4, False), ("Disney+", 8.99, 9, True), ("Amazon Prime", 8.99, 11, False),
    ("Spotify Premium", 11.99, 6, False), ("Apple iCloud+ 2TB", 8.99, 17, True), ("YouTube Premium", 12.99, 22, True),
    ("NOW Entertainment", 9.99, 14, True), ("Audible", 8.99, 2, True), ("Xbox Game Pass Ultimate", 14.99, 19, True),
    ("PlayStation Plus", 10.99, 25, True), ("PureGym", 24.99, 1, False), ("ClassPass", 29.00, 8, True),
    ("Headspace", 9.99, 13, True), ("Duolingo Max", 13.99, 16, True), ("Adobe Photoshop", 10.98, 21, True),
    ("Microsoft 365 Personal", 5.99, 10, False), ("ChatGPT Plus", 16.00, 5, False), ("Canva Pro", 10.99, 24, True),
    ("Dropbox Plus", 9.99, 18, True), ("Strava", 6.99, 27, False), ("LinkedIn Premium", 29.99, 7, False),
    ("Paramount+", 6.99, 23, True), ("Deliveroo Plus", 3.49, 12, False), ("Uber One", 5.99, 26, False),
    ("The Times Digital", 4.00, 3, False)]
assert len(subs) == 25 and sum(c for *_, c in subs) == 14
for y, m in months():
    for name, price, day, cancel in subs:
        d = dt.date(y, m, day)
        if cancel and d >= AUDIT:
            continue
        if name == "LinkedIn Premium" and (y, m) >= (2026, 7):    # dropped once the job search ended
            continue
        add(d, 3, 0, name.upper(), "Subscriptions", name, -price, "Card (recurring)")

# ---------- daily life ----------
coffee_shops = [("Pret A Manger", 3.95, .35), ("Costa Coffee", 3.75, .25), ("Grindsmith Coffee", 3.60, .25), ("Caffe Nero", 3.70, .15)]
lunch = [("Greggs", 4.85, 7.5), ("Pret A Manger", 6.5, 10.5), ("Leon", 8.5, 12.5), ("Tesco Express", 3.8, 6.9), ("Itsu", 7.9, 11.9)]
pubs = ["The Lass O'Gowrie", "Albert's Schloss", "The Briton's Protection", "Port Street Beer House", "Northern Monk Refectory", "Cask Ancoats"]
restaurants = ["Dishoom", "Rudy's Pizza", "Bundobust", "Nando's", "Wagamama", "Hawksmoor", "Federal Cafe", "Mughli"]
for d in days:
    after = d >= AUDIT
    wd = d.weekday()
    lp = payday(d.year, d.month) if d >= payday(d.year, d.month) else (payday(d.year, d.month - 1) if d.month > 1 else payday(d.year - 1, 12))
    since = (d - lp).days
    pay = 1.0 if after else (1.55 if since < 7 else 0.65 if since >= 21 else 1.0)   # payday splurge, then a skint last week
    # coffee: before = nearly every workday + half of weekends; after = some office days only
    p_coffee = (0.97 if workday(d) else 0.55) if not after else (0.30 if office(d) else 0.06)
    if rng.random() < p_coffee:
        i = rng.choice(4, p=[c[2] for c in coffee_shops])
        name, base, _ = coffee_shops[i]
        hh = rng.choice([7, 8, 8, 8, 9]) if workday(d) else rng.choice([10, 11, 12])
        add(d, hh, rng.integers(0, 60), name, "Coffee", "Coffee out", -(base + rng.choice([0, 0, 0.45, 0.80])), "Card (contactless)")
        if not after and rng.random() < 0.18:                     # the afternoon second coffee
            add(d, rng.choice([14, 15, 16]), rng.integers(0, 60), name, "Coffee", "Coffee out", -base, "Card (contactless)")
    # office days: parking + lunch
    if office(d):
        add(d, 8, rng.integers(20, 58), "RingGo - NCP Piccadilly" if not after else "RingGo - Early Bird Car Park",
            "Transport", "Parking", -(9.80 if not after else 6.20), "Card (app)")
        if rng.random() < (0.72 if not after else 0.20):
            n, lo, hi = lunch[rng.integers(len(lunch))]
            add(d, 12, rng.integers(5, 55), n, "Eating out", "Lunch", -rng.uniform(lo, hi), "Card (contactless)")
    if not workday(d) and rng.random() < 0.10:
        add(d, rng.integers(11, 17), rng.integers(0, 60), "RingGo - City Centre", "Transport", "Parking", -rng.uniform(3.5, 8), "Card (app)")
    if rng.random() < (1 / 13 if not after else 1 / 17):
        add(d, rng.integers(8, 20), rng.integers(0, 60), str(rng.choice(["Shell", "BP", "Esso", "Tesco Petrol"])), "Transport", "Fuel", -rng.uniform(42, 61), "Card")
    # drinks out
    p_drink = (0.62 if wd == 4 else 0.45 if wd == 5 else 0.12 if wd in (2, 3) else 0.05) * (0.42 if after else pay)
    if rng.random() < p_drink:
        big = rng.random() < (0.15 if not after else 0.07)
        amt = rng.uniform(55, 110) if big else rng.uniform(14, 42)
        add(d, rng.choice([19, 20, 21, 22]), rng.integers(0, 60), str(rng.choice(pubs)), "Drinks out", "Bar", -amt, "Card (contactless)")
        if not after and big and rng.random() < 0.6:
            add(d + dt.timedelta(1), rng.choice([0, 1, 1, 2]), rng.integers(0, 60), "Uber", "Transport", "Taxi home", -rng.uniform(11, 24), "Card (app)")
    # takeaway delivery
    p_take = (0.27 if wd >= 4 else 0.13) * pay if not after else (0.10 if wd in (4, 5) else 0.03)
    if rng.random() < p_take:
        add(d, rng.choice([18, 19, 20, 21]), rng.integers(0, 60), str(rng.choice(["Deliveroo", "Uber Eats", "Just Eat"])), "Eating out", "Takeaway", -rng.uniform(17, 34), "Card (app)")
    if wd >= 4 and rng.random() < (0.07 * pay if not after else 0.05):
        add(d, rng.choice([18, 19, 20]), rng.integers(0, 60), str(rng.choice(restaurants)), "Eating out", "Restaurant", -rng.uniform(28, 72), "Card")
    # groceries: before = convenience top-ups; after = weekly Aldi big shop + meal prep
    if not after:
        if rng.random() < 0.38:
            add(d, rng.choice([18, 19, 20]), rng.integers(0, 60), str(rng.choice(["Tesco Express", "Sainsbury's Local", "Co-op Food"])), "Groceries", "Top-up", -rng.uniform(6, 24), "Card (contactless)")
        if wd == 5 and rng.random() < 0.55:
            add(d, 11, rng.integers(0, 60), str(rng.choice(["Tesco Extra", "Sainsbury's"])), "Groceries", "Big shop", -rng.uniform(38, 66), "Card")
    else:
        if wd == 6:
            add(d, 10, rng.integers(0, 60), "Aldi", "Groceries", "Big shop", -rng.uniform(52, 74), "Card")
        elif rng.random() < 0.15:
            add(d, 18, rng.integers(0, 60), str(rng.choice(["Co-op Food", "Tesco Express"])), "Groceries", "Top-up", -rng.uniform(4, 14), "Card (contactless)")
        if wd == 5 and (d - AUDIT).days % 14 < 7:                # beans for the machine, every fortnight
            add(d, 9, 30, "Grindsmith Coffee (beans)", "Coffee", "Beans at home", -8.50, "Card")
    if rng.random() < (0.10 * pay if not after else 0.06):
        add(d, rng.integers(9, 23), rng.integers(0, 60), str(rng.choice(["Amazon.co.uk", "Amazon.co.uk", "ASOS", "Boots", "Primark", "Argos", "Uniqlo"])), "Shopping", "General", -rng.lognormal(3.0, 0.6), "Card")

# ---------- one-offs ----------
oneoffs = [
    (dt.date(2025, 6, 14), "Ryanair", "Travel", "Flights", -189.98), (dt.date(2025, 8, 11), "Booking.com", "Travel", "Hotel", -412.00),
    (dt.date(2025, 9, 2), "Admiral Insurance", "Transport", "Car insurance", -486.20), (dt.date(2025, 10, 18), "Kwik Fit", "Transport", "MOT & service", -214.50),
    (dt.date(2025, 11, 28), "Amazon.co.uk", "Shopping", "Black Friday", -264.97), (dt.date(2025, 12, 6), "John Lewis", "Shopping", "Christmas gifts", -318.40),
    (dt.date(2025, 12, 13), "Selfridges", "Shopping", "Christmas gifts", -176.00), (dt.date(2025, 12, 19), "Albert's Schloss", "Drinks out", "Work Christmas do", -96.40),
    (dt.date(2026, 1, 9), "Klarna", "Shopping", "Buy now pay later", -88.32), (dt.date(2026, 1, 24), "Klarna", "Shopping", "Buy now pay later", -88.32),
    (dt.date(2026, 2, 3), "Amazon.co.uk", "Shopping", "Coffee machine", -149.00), (dt.date(2026, 2, 7), "Amazon.co.uk", "Shopping", "Meal-prep containers", -21.99),
    (dt.date(2026, 2, 9), "Klarna", "Shopping", "Buy now pay later", -88.32),
    (dt.date(2026, 5, 23), "easyJet", "Travel", "Flights", -142.36), (dt.date(2026, 8, 17), "Airbnb", "Travel", "Lisbon trip", -368.00),
    (dt.date(2026, 9, 2), "Admiral Insurance", "Transport", "Car insurance", -431.75), (dt.date(2026, 10, 12), "Kwik Fit", "Transport", "MOT & service", -96.00)]
for d, mer, c, s, a in oneoffs:
    add(d, rng.integers(9, 21), rng.integers(0, 60), mer, c, s, a, "Card")
add(dt.date(2026, 8, 14), 10, 1, "From Easy Saver", "Income", "Savings withdrawal", 368.00, "Bank transfer")

df = pd.DataFrame(rows).sort_values(["date", "time"]).reset_index(drop=True)
df["balance"] = (2400.00 + df.amount.cumsum()).round(2)
df["period"] = np.where(pd.to_datetime(df.date) >= pd.Timestamp(AUDIT), "After audit", "Before audit")
df.insert(0, "txn_id", [f"T{100001 + i}" for i in range(len(df))])
df.to_csv("transactions.csv", index=False)

# savings account ledger
sv = df[df.category == "Savings"][["date", "time", "subcategory", "amount"]].copy()
sv["amount"] = -sv.amount
sv = pd.concat([sv, pd.DataFrame([dict(date=dt.date(2026, 8, 14), time="10:00", subcategory="Withdrawal for holiday", amount=-368.00)])])
sv = sv.sort_values(["date", "time"]).reset_index(drop=True)
sv["savings_balance"] = (420.00 + sv.amount.cumsum()).round(2)
sv.to_csv("savings.csv", index=False)
pd.DataFrame(subs, columns=["subscription", "monthly_price", "billing_day", "cancelled_at_audit"]).to_csv("subscriptions.csv", index=False)

# ---------- sanity summary ----------
df["month"] = pd.to_datetime(df.date).dt.to_period("M")
spend = df[(df.amount < 0) & (df.category != "Savings")]
print(len(df), "transactions | current a/c min", df.balance.min(), "end", df.balance.iloc[-1], "| savings end", sv.savings_balance.iloc[-1])
print((spend.groupby(["period", "category"]).amount.sum() / -9).unstack(0).round(0))
m = df.groupby("month").apply(lambda x: pd.Series({"in": x[x.amount > 0].amount.sum(),
                                                    "spend": -x[(x.amount < 0) & (x.category != "Savings")].amount.sum(),
                                                    "saved": -x[x.category == "Savings"].amount.sum()}))
m["bal_end"] = df.groupby("month").balance.last()
print(m.round(0).to_string())
