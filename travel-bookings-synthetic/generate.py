"""Generates the SYNTHETIC sample data for the Qibla case study.

Nothing here is a real customer, sale or marketing record. The numbers are drawn from a seeded random
generator and shaped to follow the business's own approximate account: 2-3 bookings a month by phone
and referral in 2021, an online booking platform, then automated flight-search agents, ending at
60+ bookings a month (200+ in peak season) with a team of 4.

Run:  python generate.py        -> out/qibla_{bookings,marketing,operations}_synthetic.csv
"""
import os
import numpy as np
import pandas as pd

# ------------------------------------------------------------------ CONFIG (edit here, nowhere else)
SEED = 20261121
START, END = '2021-01-01', '2025-12-31'          # snapshot taken at END
# Phase start dates are PLACEHOLDERS until the owner confirms the real launch months.
PLATFORM_LIVE = '2021-05-01'                      # online booking platform + paid channels start (about four months in; exact month is a placeholder)
AGENTS_LIVE = '2023-01-01'                        # flight-search agents: quotes drop to minutes
PHASES = ['Manual', 'Booking platform', 'Platform + flight-search agents']
TEAM_STEPS = [('2021-01-01', 20), ('2022-07-01', 14), ('2023-01-01', 9), ('2023-04-01', 6), ('2023-10-01', 4)]  # placeholders too

# First day of Ramadan and Day of Arafah (9 Dhul Hijjah, the main day of Hajj) as announced in Saudi Arabia.
# Both move about 11 days earlier each year. Sources: Saudi Supreme Court announcements as reported by
# Arab News / Asharq Al-Awsat / Morocco World News (Ramadan), timeanddate.com "Arafat Day" (Hajj).
RAMADAN = {2021: '2021-04-13', 2022: '2022-04-02', 2023: '2023-03-23', 2024: '2024-03-11', 2025: '2025-03-01', 2026: '2026-02-18'}
ARAFAH = {2021: '2021-07-19', 2022: '2022-07-08', 2023: '2023-06-27', 2024: '2024-06-15', 2025: '2025-06-05', 2026: '2026-05-26'}
UMRAH_REOPENED = '2021-08-10'    # Saudi Arabia reopened Umrah to overseas pilgrims in August 2021
# Hajj places the agency can sell each year (a quota-style cap, counted in travellers).
# 2021: Hajj was limited to 60,000 people already inside Saudi Arabia, so no overseas places. 2022: reopened at reduced numbers.
HAJJ_SEATS = {2021: 0, 2022: 30, 2023: 100, 2024: 105, 2025: 110}
HAJJ_DEMAND = {2022: 24, 2023: 48, 2024: 80, 2025: 92}   # bookings people would make if places were unlimited

UMRAH_BASE, FLIGHT_BASE = 37.0, 33.0     # bookings a month outside the season, at the start of 2023
YEARLY_GROWTH = 0.05                     # underlying growth per year from 2023
RAMADAN_PEAK = 3.2                       # Umrah bookings multiply by up to (1 + this) ahead of Ramadan
PEAK_LEAD_DAYS, PEAK_WIDTH_DAYS = 50, 26 # the booking rush is centred this many days before Ramadan starts

PACKAGES = ['Umrah Economy', 'Umrah Standard', 'Umrah Premium', 'Hajj Standard', 'Hajj VIP', 'Flights Only']
PRICE_2023 = {'Umrah Economy': 1150, 'Umrah Standard': 1650, 'Umrah Premium': 2700, 'Hajj Standard': 4300, 'Hajj VIP': 6900, 'Flights Only': 540}  # GBP per traveller
PRICE_INFLATION = 0.07
CHANNELS = ['Facebook Ads', 'Instagram Ads', 'Google Search', 'WhatsApp Broadcast', 'Referral', 'Returning customer', 'Phone / walk-in']
MARKETING_CHANNELS = CHANNELS[:4]
CHANNEL_MIX = {   # share of bookings by phase, then by year from 2023, before the package tilt below
    'manual':   [0, 0, 0, 0, .55, .05, .40],
    'platform': [.17, .08, .10, .06, .30, .05, .24],
    2023: [.21, .10, .17, .10, .21, .09, .12],
    2024: [.19, .09, .19, .11, .19, .15, .08],
    2025: [.17, .08, .20, .11, .17, .21, .06],
}
PACKAGE_TILT = {  # which channels each package leans towards
    'Flights Only':   [.8, .7, 1.6, .7, .8, 1.0, 1.1],
    'Umrah Economy':  [1.3, 1.5, 1.0, 1.2, .9, .8, .9],
    'Umrah Standard': [1, 1, 1, 1, 1, 1, 1],
    'Umrah Premium':  [.8, .7, .9, 1.0, 1.3, 1.4, 1.1],
    'Hajj Standard':  [.7, .4, .7, 1.3, 1.5, 1.5, 1.2],
    'Hajj VIP':       [.3, .2, .4, 1.0, 2.0, 2.0, 1.6],
}
CITIES = ['Lagos', 'Abuja', 'Kano', 'Port Harcourt', 'Ibadan']
CITY_MIX = {'Flights': [.50, .22, .09, .12, .07], 'Umrah': [.44, .22, .20, .06, .08], 'Hajj': [.36, .23, .30, .04, .07]}
TRAVELLERS = {'Flights': [.55, .25, .10, .06, .03, .01], 'Umrah': [.30, .34, .14, .13, .06, .03], 'Hajj': [.42, .44, .07, .05, .015, .005]}
# Funnel per marketing channel: cost per click (GBP, at launch), yearly drift in that cost, extra cost in the season,
# click-through rate, click -> enquiry, enquiry -> booking, yearly drift in enquiry -> booking.
FUNNEL = {
    'Facebook Ads':       dict(cpc=0.16, cpc_drift=1.15, peak=0.25, ctr=0.011, c2e=0.040, e2b=0.050, e2b_drift=1.00),
    'Instagram Ads':      dict(cpc=0.07, cpc_drift=1.10, peak=0.20, ctr=0.007, c2e=0.022, e2b=0.030, e2b_drift=0.92),
    'Google Search':      dict(cpc=0.50, cpc_drift=1.04, peak=0.60, ctr=0.048, c2e=0.110, e2b=0.150, e2b_drift=1.00),
    'WhatsApp Broadcast': dict(cpc=0.42, cpc_drift=1.03, peak=0.00, ctr=0.060, c2e=0.200, e2b=0.220, e2b_drift=1.00),
}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
# ------------------------------------------------------------------ end of config

rng = np.random.default_rng(SEED)
D = pd.Timestamp
days = pd.date_range(START, END, freq='D')
t_platform, t_agents = D(PLATFORM_LIVE), D(AGENTS_LIVE)


def bump(dates, centre, width):
    return np.exp(-0.5 * ((dates - centre).days.values / width) ** 2)


def ramadan_bump(dates):
    """0..1: how close a booking day is to the pre-Ramadan rush (peaks PEAK_LEAD_DAYS before Ramadan starts)."""
    b = np.zeros(len(dates))
    for y, r in RAMADAN.items():
        b = np.maximum(b, bump(dates, D(r) - pd.Timedelta(days=PEAK_LEAD_DAYS), PEAK_WIDTH_DAYS))
    return b


def level(dates):
    """How big the business is on a given day, relative to the start of 2023."""
    yrs = (dates - t_agents).days.values / 365.25
    out = np.where(yrs >= 0, (1 + YEARLY_GROWTH) ** yrs, 0.0)
    ramp23 = np.clip(0.55 + 0.45 * (dates - t_agents).days.values / 110, 0.55, 1.0)     # agents phase takes ~4 months to bed in
    out = out * ramp23
    in22 = (dates >= t_platform) & (dates < t_agents)
    frac = (dates - t_platform).days.values / max(1, (t_agents - t_platform).days)
    out = np.where(in22, 0.12 + 0.22 * frac, out)                                        # platform phase: climbing towards ~25 a month
    return out


RB = ramadan_bump(days)
LV = level(days)
doy_month = days.month.values
amp = np.where(days < t_agents, 1.1, RAMADAN_PEAK)
umrah_rate = UMRAH_BASE / 30.44 * LV * (1 + amp * RB) * (1 + 0.22 * np.isin(doy_month, [10, 11]))   # Oct-Nov: December-holiday Umrah
umrah_rate = np.where(days < D(UMRAH_REOPENED), 0.0, umrah_rate)                                     # no overseas Umrah before the reopening
flight_rate = FLIGHT_BASE / 30.44 * LV * (1 + 0.30 * np.isin(doy_month, [10, 11]) + 0.18 * np.isin(doy_month, [6]))

rows = []
# ---- manual phase: 2 or 3 bookings a month, phone and referral only
for m in pd.date_range(START, t_platform - pd.Timedelta(days=1), freq='MS'):
    md = days[(days >= m) & (days < m + pd.offsets.MonthBegin(1))]
    n = 3 if rng.random() < 0.35 + 0.4 * RB[days.get_indexer(md)].mean() else 2
    for d in rng.choice(md, n, replace=False):
        d = D(d)
        grp = 'Umrah' if (d >= D(UMRAH_REOPENED) and rng.random() < 0.45) else 'Flights'
        rows.append((d, grp, False))

# ---- from the platform launch: Umrah and flights from daily rates
for i, d in enumerate(days):
    if d < t_platform:
        continue
    for _ in range(rng.poisson(umrah_rate[i])):
        rows.append((d, 'Umrah', rng.random() < amp[i] * RB[i] / (1 + amp[i] * RB[i])))   # True = travelling for Ramadan
    for _ in range(rng.poisson(flight_rate[i])):
        rows.append((d, 'Flights', False))

# ---- Hajj: demand arrives 125..26 days before the Day of Arafah; sales stop when the year's places are gone
hajj_lost = {}
for y, demand in HAJJ_DEMAND.items():
    a = D(ARAFAH[y])
    window = pd.date_range(a - pd.Timedelta(days=125), a - pd.Timedelta(days=26))
    w = bump(window, a - pd.Timedelta(days=85), 24); w = w / w.sum()
    wanted = sorted(D(x) for x in rng.choice(window, rng.poisson(demand), p=w))
    seats, lost = 0, 0
    for d in wanted:
        n = int(rng.choice(np.arange(1, 7), p=TRAVELLERS['Hajj']))
        if seats + n > HAJJ_SEATS[y]:
            lost += 1
            continue
        seats += n
        rows.append((d, 'Hajj', n))
    hajj_lost[y] = (lost, seats)

rows.sort(key=lambda r: r[0])
month_count = pd.Series([r[0].strftime('%Y-%m') for r in rows]).value_counts()

recs = []
for d, grp, flag in rows:
    y = d.year
    if grp == 'Umrah':
        pkg = rng.choice(['Umrah Economy', 'Umrah Standard', 'Umrah Premium'], p=[.45, .38, .17])
    elif grp == 'Hajj':
        pkg = rng.choice(['Hajj Standard', 'Hajj VIP'], p=[.78, .22])
    else:
        pkg = 'Flights Only'
    # channel
    mix = np.array(CHANNEL_MIX['manual' if d < t_platform else 'platform' if d < t_agents else y], float)
    if t_platform <= d < t_agents:                  # paid channels are still being set up in the first months after launch
        mix[:4] *= np.clip(0.45 + 0.55 * (d - t_platform).days / 240, 0.45, 1.0)
    p = mix * np.array(PACKAGE_TILT[pkg]); p = p / p.sum()
    ch = rng.choice(CHANNELS, p=p)
    city = rng.choice(CITIES, p=CITY_MIX[grp])
    trav = flag if grp == 'Hajj' else int(rng.choice(np.arange(1, 7), p=TRAVELLERS[grp]))
    # travel date: 3-15 weeks after booking
    if grp == 'Hajj':
        lead = int(np.clip((D(ARAFAH[y]) - pd.Timedelta(days=int(rng.integers(5, 21))) - d).days, 21, 105))
    elif grp == 'Umrah' and flag:
        r = min((D(x) for x in RAMADAN.values()), key=lambda x: abs((x - pd.Timedelta(days=PEAK_LEAD_DAYS) - d).days))
        lead = int(np.clip((r + pd.Timedelta(days=int(rng.integers(-5, 23))) - d).days, 21, 105))
    else:
        lead = int(rng.integers(21, 106))
    travel = (d + pd.Timedelta(days=lead)).replace(day=1)
    # value
    price = PRICE_2023[pkg] * (1 + PRICE_INFLATION) ** ((d - t_agents).days / 365.25) * rng.lognormal(0, 0.10)
    if grp == 'Umrah' and flag:
        price *= 1.12                                # Ramadan departures cost more
    if trav >= 4:
        price *= 0.96                                # small group discount
    if city == 'Port Harcourt':
        price *= 1.05
    value = int(round(price * trav / 5) * 5)
    # booked via
    if d < t_platform or ch == 'Phone / walk-in':
        web = 0.0
    elif d < t_agents:
        web = {'Referral': .35, 'Returning customer': .35, 'WhatsApp Broadcast': .60}.get(ch, .80)
    else:
        web = {'Referral': .65, 'Returning customer': .70 + 0.05 * (y - 2023), 'WhatsApp Broadcast': .85}.get(ch, .93)
    if pkg == 'Hajj VIP':
        web *= 0.6
    via = 'Website' if rng.random() < web else 'Phone / office'
    # quote response (minutes)
    if d < t_platform:
        q = rng.lognormal(np.log(210), 0.60)
    elif d < t_agents:
        fade = 1 - 0.4 * (d - t_platform).days / (t_agents - t_platform).days
        q = rng.lognormal(np.log((60 if via == 'Website' else 150) * fade), 0.55)
    else:
        busy = 1 + 0.8 * max(0, month_count[d.strftime('%Y-%m')] - 100) / 120     # four people get slower in the rush
        q = rng.lognormal(np.log((6 if via == 'Website' else 18) * busy * (3 if grp == 'Hajj' else 1)), 0.50)
    q = int(np.clip(round(q), 1, 2880))
    # payment status at the snapshot date
    pc = 0.05 + (0.03 if grp == 'Hajj' else 0) + {'Instagram Ads': .05, 'Facebook Ads': .02, 'Returning customer': -.02}.get(ch, 0) \
        + (0.02 if trav >= 4 else 0) + (0.05 if y == 2021 else 0)
    if travel > D(END):
        status = rng.choice(['Deposit paid', 'Paid in full', 'Cancelled'], p=[.62, .34, .04])
    elif travel == D(END).replace(day=1):
        status = rng.choice(['Deposit paid', 'Paid in full', 'Cancelled'], p=[.15, .85 - pc, pc])
    else:
        status = 'Cancelled' if rng.random() < pc else 'Paid in full'
    recs.append(dict(d=d, travel=travel, pkg=pkg, ch=ch, city=city, trav=trav, value=value, via=via, status=status, q=q))

b = pd.DataFrame(recs)
b['seq'] = b.groupby(b.d.dt.year).cumcount() + 1
bookings = pd.DataFrame({
    'Booking ID': 'QB-' + b.d.dt.year.astype(str) + '-' + b.seq.astype(str).str.zfill(4),
    'Booking Date': b.d.dt.strftime('%Y-%m-%d'),
    'Travel Month': b.travel.dt.strftime('%Y-%m-%d'),
    'Package': b.pkg, 'Channel': b.ch, 'Departure City': b.city, 'Travellers': b.trav.astype(int),
    'Booking Value (GBP)': b.value.astype(int), 'Booked Via': b.via, 'Payment Status': b.status,
    'Quote Response (minutes)': b.q.astype(int),
})
b['month'] = b.d.values.astype('datetime64[M]')

# ---- marketing: build each channel-month's funnel back from its bookings, so the two files agree exactly
months22 = pd.date_range(PLATFORM_LIVE, END, freq='MS')   # marketing starts with the platform
mrows = []
cnt = b[b.ch.isin(MARKETING_CHANNELS)].groupby(['month', 'ch']).size()
rb_month = pd.Series(RB, index=days).resample('MS').mean()
for m in months22:
    yrs = (m - t_platform).days / 365.25
    learn = np.clip(0.6 + 0.4 * yrs, 0.6, 1.0)        # first-year campaigns convert worse
    for ch in MARKETING_CHANNELS:
        f = FUNNEL[ch]
        n = int(cnt.get((m, ch), 0))
        noise = lambda s=0.12: rng.lognormal(0, s)
        e2b = f['e2b'] * f['e2b_drift'] ** yrs * learn * noise()
        enq = max(n, int(round(max(n, 0.6) / e2b)))
        clicks = max(enq, int(round(enq / (f['c2e'] * noise()))))
        impressions = int(round(clicks / (f['ctr'] * noise(0.10))))
        cpc = f['cpc'] * f['cpc_drift'] ** yrs * (1 + f['peak'] * rb_month[m]) * noise(0.08)
        mrows.append({'Month': m.strftime('%Y-%m-%d'), 'Channel': ch, 'Impressions': impressions, 'Clicks': clicks,
                      'Ad Spend (GBP)': round(clicks * cpc, 2), 'Enquiries': enq, 'Bookings': n})
marketing = pd.DataFrame(mrows)

# ---- operations: one row per month
team = pd.Series({D(k): v for k, v in TEAM_STEPS})
orows = []
for m in pd.date_range(START, END, freq='MS'):
    x = b[b.month == m]
    size = int(team[team.index <= m].iloc[-1])
    phase = PHASES[0] if m < t_platform else PHASES[1] if m < t_agents else PHASES[2]
    orows.append({'Month': m.strftime('%Y-%m-%d'), 'Team Size': size, 'Bookings': int(len(x)),
                  'Bookings per Staff Member': round(len(x) / size, 2), 'Avg Quote Response (minutes)': round(float(x.q.mean()), 1),
                  'Revenue (GBP)': int(x.loc[x.status != 'Cancelled', 'value'].sum()), 'Operating Phase': phase})
operations = pd.DataFrame(orows)

# ---- checks: the three files must agree
assert operations.Bookings.sum() == len(bookings)
assert operations['Revenue (GBP)'].sum() == int(b.loc[b.status != 'Cancelled', 'value'].sum())
chk = b[b.ch.isin(MARKETING_CHANNELS)].groupby([b.month.dt.strftime('%Y-%m-%d'), 'ch']).size()
mk = marketing.set_index(['Month', 'Channel']).Bookings
assert mk.sum() == chk.sum() and all(mk.get(k, 0) == v for k, v in chk.items())
assert (marketing.Enquiries >= marketing.Bookings).all() and (marketing.Clicks >= marketing.Enquiries).all()
assert (marketing.Impressions >= marketing.Clicks).all()
assert b[(b.d < t_platform)].ch.isin(['Referral', 'Returning customer', 'Phone / walk-in']).all()
lead_days = (b.travel + pd.offsets.MonthEnd(0) - b.d).dt.days
assert lead_days.min() >= 21 and ((b.travel - b.d).dt.days <= 105).all()
for y, cap in HAJJ_SEATS.items():
    assert b[(b.d.dt.year == y) & b.pkg.str.startswith('Hajj')].trav.sum() <= cap

os.makedirs(OUT, exist_ok=True)
bookings.to_csv(os.path.join(OUT, 'qibla_bookings_synthetic.csv'), index=False)
marketing.to_csv(os.path.join(OUT, 'qibla_marketing_synthetic.csv'), index=False)
operations.to_csv(os.path.join(OUT, 'qibla_operations_synthetic.csv'), index=False)

if __name__ == '__main__':
    print('bookings', len(bookings), '| marketing rows', len(marketing), '| operations rows', len(operations))
    op = operations.assign(y=operations.Month.str[:4])
    print(op.groupby('y').Bookings.agg(['sum', 'min', 'max']).to_string())
    print('hajj (lost demand, seats sold):', hajj_lost)
    print(op[['Month', 'Team Size', 'Bookings', 'Avg Quote Response (minutes)', 'Revenue (GBP)']].iloc[:26].to_string())
    exp = pd.Series(umrah_rate + flight_rate, index=days).resample('MS').sum().round(0)
    print('expected umrah+flights:', exp.iloc[24:].astype(int).tolist())
