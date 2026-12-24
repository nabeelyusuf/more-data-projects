"""Analysis of the SYNTHETIC Qibla sample data. Reads out/*.csv (from generate.py), writes the aggregates the web page
and the Tableau workbook use. Every number quoted on the page comes from summary.json written here."""
import os, json, shutil
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
SITE = os.path.join(HERE, 'results')
TAB = os.path.join(HERE, 'tableau')
for d in (SITE, TAB):
    os.makedirs(d, exist_ok=True)
RAMADAN = {2021: '2021-04-13', 2022: '2022-04-02', 2023: '2023-03-23', 2024: '2024-03-11', 2025: '2025-03-01', 2026: '2026-02-18',
           2027: '2027-02-08'}   # 2027 is the astronomically expected date, used only to place the end of the 2026 forecast
ARAFAH = {2022: '2022-07-08', 2023: '2023-06-27', 2024: '2024-06-15', 2025: '2025-06-05', 2026: '2026-05-26'}
PAID = ['Facebook Ads', 'Instagram Ads', 'Google Search', 'WhatsApp Broadcast']

B = pd.read_csv(os.path.join(OUT, 'qibla_bookings_synthetic.csv'), parse_dates=['Booking Date', 'Travel Month'])
M = pd.read_csv(os.path.join(OUT, 'qibla_marketing_synthetic.csv'), parse_dates=['Month'])
O = pd.read_csv(os.path.join(OUT, 'qibla_operations_synthetic.csv'), parse_dates=['Month'])
B['month'] = B['Booking Date'].values.astype('datetime64[M]')
B['year'] = B['Booking Date'].dt.year
B['val'] = B['Booking Value (GBP)']
B['kept'] = B['Payment Status'] != 'Cancelled'
B['group'] = B.Package.str.split().str[0].replace({'Flights': 'Flights only'})
K = {}

# ---------- reconciliation
assert O.Bookings.sum() == len(B)
assert O['Revenue (GBP)'].sum() == B.loc[B.kept, 'val'].sum()
mk = M.groupby('Channel').Bookings.sum()
bk = B.groupby('Channel').size()
assert all(mk[c] == bk[c] for c in PAID)
K['rows'] = dict(bookings=len(B), marketing=len(M), operations=len(O))

# ---------- 1. growth
O['year'] = O.Month.dt.year
ph = O.groupby('Operating Phase', sort=False).agg(months=('Bookings', 'size'), avg=('Bookings', 'mean'), lo=('Bookings', 'min'),
                                                   hi=('Bookings', 'max'), quote=('Avg Quote Response (minutes)', 'mean'))
K['phases'] = [dict(phase=p, months=int(r.months), avg=round(r.avg, 1), lo=int(r.lo), hi=int(r.hi)) for p, r in ph.iterrows()]
yr = O.groupby('year').agg(bookings=('Bookings', 'sum'), avg=('Bookings', 'mean'), lo=('Bookings', 'min'), hi=('Bookings', 'max'),
                           revenue=('Revenue (GBP)', 'sum'))
K['years'] = [dict(year=int(y), bookings=int(r.bookings), avg=round(r.avg, 1), lo=int(r.lo), hi=int(r.hi), revenue=int(r.revenue)) for y, r in yr.iterrows()]
pk = O.loc[O.Bookings.idxmax()]
K['peak'] = dict(month=pk.Month.strftime('%Y-%m'), bookings=int(pk.Bookings))
K['total_revenue'] = int(O['Revenue (GBP)'].sum())
K['growth_multiple'] = round(yr.loc[2025, 'avg'] / ph.avg.iloc[0], 0)

# ---------- 2. marketing
M['year'] = M.Month.dt.year
def funnel(df):
    s = df[['Impressions', 'Clicks', 'Ad Spend (GBP)', 'Enquiries', 'Bookings']].sum()
    return dict(spend=round(float(s['Ad Spend (GBP)'])), impressions=int(s.Impressions), clicks=int(s.Clicks), enquiries=int(s.Enquiries),
                bookings=int(s.Bookings), cpc=round(s['Ad Spend (GBP)'] / s.Clicks, 3), ctr=round(s.Clicks / s.Impressions, 4),
                c2e=round(s.Enquiries / s.Clicks, 4), e2b=round(s.Bookings / s.Enquiries, 4), cpb=round(s['Ad Spend (GBP)'] / s.Bookings, 2))
val_ch = B[B.kept].groupby(['year', 'Channel']).val.sum()
can_ch = B[B['Travel Month'] < '2025-12-01'].groupby('Channel').kept.agg(lambda s: 1 - s.mean())
K['channels'] = {}
for c in PAID:
    d = funnel(M[M.Channel == c])
    d['by_year'] = {int(y): funnel(g) for y, g in M[M.Channel == c].groupby('year')}
    for y in d['by_year']:
        d['by_year'][y]['value'] = int(val_ch.get((y, c), 0))
        d['by_year'][y]['value_per_pound'] = round(val_ch.get((y, c), 0) / d['by_year'][y]['spend'], 1)
    d['cancel_rate'] = round(float(can_ch[c]), 4)
    K['channels'][c] = d
K['all_channels_cancel'] = {c: round(float(v), 4) for c, v in can_ch.items()}
K['mkt_total'] = funnel(M)
K['mkt_2025'] = funnel(M[M.year == 2025])
g25 = M[(M.year == 2025) & (M.Channel == 'Google Search')].copy()
g25['cpb'] = g25['Ad Spend (GBP)'] / g25.Bookings
peak_m = g25[g25.Month.dt.month.isin([12, 1, 2, 3])]; off_m = g25[~g25.Month.dt.month.isin([12, 1, 2, 3])]
K['google_peak_cpb'] = round(peak_m['Ad Spend (GBP)'].sum() / peak_m.Bookings.sum(), 2)
K['google_off_cpb'] = round(off_m['Ad Spend (GBP)'].sum() / off_m.Bookings.sum(), 2)
# "next pound": move half of Instagram's 2025 budget to Google, priced at Google's dearer peak-month cost per booking
ig, go = K['channels']['Instagram Ads']['by_year'][2025], K['channels']['Google Search']['by_year'][2025]
move = round(ig['spend'] / 2, -2)
K['next_pound'] = dict(move=int(move), lost=round(move / ig['cpb']), gained=round(move / K['google_peak_cpb']))
K['next_pound']['net'] = K['next_pound']['gained'] - K['next_pound']['lost']
K['next_pound']['gained_if_double'] = round(move / (2 * K['google_peak_cpb']))
K['next_pound']['net_if_double'] = K['next_pound']['gained_if_double'] - K['next_pound']['lost']
K['paid_share_2025'] = round(K['mkt_2025']['bookings'] / int((B.year == 2025).sum()), 4)
K['spend_share_2025'] = {c: round(K['channels'][c]['by_year'][2025]['spend'] / K['mkt_2025']['spend'], 4) for c in PAID}
K['booking_share_2025'] = {c: round(K['channels'][c]['by_year'][2025]['bookings'] / K['mkt_2025']['bookings'], 4) for c in PAID}
share = B.groupby(['year', 'Channel']).size().unstack(fill_value=0)
K['channel_share'] = {int(y): {c: round(v / r.sum(), 4) for c, v in r.items()} for y, r in share.iterrows()}
ret = B.groupby('year').Channel.apply(lambda s: (s == 'Returning customer').mean())
K['returning_share'] = {int(y): round(float(v), 4) for y, v in ret.items()}
mm = M.assign(m=M.Month.dt.strftime('%Y-%m'))[['m', 'Channel', 'Ad Spend (GBP)', 'Bookings', 'Clicks', 'Enquiries']]
K['mkt_monthly'] = [[r.m, PAID.index(r.Channel), round(r['Ad Spend (GBP)']), int(r.Bookings)] for _, r in mm.iterrows()]

# ---------- 3. seasonality and forecast
heat = O.assign(m=O.Month.dt.month).pivot(index='year', columns='m', values='Bookings')
K['heat'] = {int(y): [int(v) for v in r] for y, r in heat.iterrows()}
K['ramadan'] = RAMADAN; K['arafah'] = ARAFAH
K['peak_month_by_year'] = {int(y): int(r.idxmax()) for y, r in heat.iterrows() if y >= 2023}
mix = B[B.year >= 2023].groupby([B['Booking Date'].dt.month, 'group']).size().unstack(fill_value=0) / 3
K['mix_by_month'] = {g: [round(float(v), 1) for v in mix[g]] for g in ['Umrah', 'Hajj', 'Flights only']}
hj = B[B.group == 'Hajj'].groupby('year').agg(bookings=('val', 'size'), seats=('Travellers', 'sum'), last=('Booking Date', 'max'))
K['hajj'] = {int(y): dict(bookings=int(r.bookings), seats=int(r.seats), last=r['last'].strftime('%Y-%m-%d'),
                          days_before=int((pd.Timestamp(ARAFAH[y]) - r['last']).days)) for y, r in hj.iterrows()}

daily = B.groupby('Booking Date').size().reindex(pd.date_range('2021-01-01', '2025-12-31'), fill_value=0)
R = [pd.Timestamp(v) for v in RAMADAN.values()]
def offset(dates):
    """days from each date to the nearest first day of Ramadan (negative = before)"""
    return np.array([min(((d - r).days for r in R), key=abs) for d in dates])

def fit_profile(train_years, half=10):
    """bookings a day = level of that year x a shape that depends only on days-to-Ramadan. Fitted by alternating the two."""
    d = daily[daily.index.year.isin(train_years)]
    off = offset(d.index); yrs = d.index.year.values
    level = {y: d[yrs == y].mean() for y in train_years}
    for _ in range(8):
        lv = np.array([level[y] for y in yrs])
        raw = pd.Series(d.values).groupby(off).sum() / pd.Series(lv).groupby(off).sum()
        full = raw.reindex(range(-190, 191)).interpolate(limit_direction='both')
        prof = full.rolling(2 * half + 1, center=True, min_periods=1).mean()
        level = {y: d[yrs == y].sum() / prof.reindex(off[yrs == y]).sum() for y in train_years}
    return prof, level

def forecast(train_years, target, aligned=True):
    idx = pd.date_range(f'{target}-01-01', f'{target}-12-31')
    a, b = train_years[-2], train_years[-1]
    if aligned:
        prof, level = fit_profile(train_years)
        g = level[b] / level[a]
        f = pd.Series(level[b] * g * prof.reindex(offset(idx)).values, index=idx)
        return f.resample('MS').sum(), g
    mo = daily.resample('MS').sum()
    g = mo[mo.index.year == b].sum() / mo[mo.index.year == a].sum()
    return pd.Series(mo[mo.index.year == b].values * g, index=pd.date_range(f'{target}-01-01', periods=12, freq='MS')), g

actual25 = daily[daily.index.year == 2025].resample('MS').sum()
fa, ga = forecast([2023, 2024], 2025, aligned=False)
fb, gb = forecast([2023, 2024], 2025, aligned=True)
mape = lambda f: float((abs(f.values - actual25.values) / actual25.values).mean())
K['holdout'] = dict(actual=[int(v) for v in actual25], calendar=[round(float(v)) for v in fa], ramadan=[round(float(v)) for v in fb],
                    mape_calendar=round(mape(fa), 4), mape_ramadan=round(mape(fb), 4), growth_calendar=round(float(ga), 3), growth_ramadan=round(float(gb), 3),
                    total_actual=int(actual25.sum()), total_calendar=round(float(fa.sum())), total_ramadan=round(float(fb.sum())))
shape = lambda f: float((abs(f.values * actual25.sum() / f.sum() - actual25.values) / actual25.values).mean())   # error left once the yearly total is right
K['holdout'].update(shape_calendar=round(shape(fa), 4), shape_ramadan=round(shape(fb), 4), actual_growth=round(float(actual25.sum() / daily[daily.index.year == 2024].sum()), 3),
                    over_calendar=round(float(fa.sum() / actual25.sum() - 1), 3), over_ramadan=round(float(fb.sum() / actual25.sum() - 1), 3))
f26, g26 = forecast([2024, 2025], 2026, aligned=True)
K['forecast26'] = dict(months=[round(float(v)) for v in f26], growth=round(float(g26), 3), total=round(float(f26.sum())),
                       peak_month=int(f26.idxmax().month), peak=round(float(f26.max())), low=round(float(f26.min())),
                       dec_feb_share=round(float(f26.iloc[[0, 1, 11]].sum() / f26.sum()), 3),
                       per_staff_peak=round(float(f26.max()) / 4, 1), per_staff_low=round(float(f26.min()) / 4, 1))
a25 = actual25.values
K['dec_mar_share_2025'] = round(float((a25[[0, 1, 2, 11]].sum()) / a25.sum()), 3)

# ---------- 4. operations
K['ops'] = [[r.Month.strftime('%Y-%m'), int(r['Team Size']), int(r.Bookings), float(r['Bookings per Staff Member']),
             float(r['Avg Quote Response (minutes)']), int(r['Revenue (GBP)']), r['Operating Phase']] for _, r in O.iterrows()]
qp = B.assign(phase=B.month.map(O.set_index('Month')['Operating Phase'])).groupby('phase', sort=False)['Quote Response (minutes)']
K['quote'] = {p: dict(median=float(s.median()), p90=float(s.quantile(.9)), mean=round(float(s.mean()), 1)) for p, s in qp}
ag = B[B.year >= 2023]
busy = ag.assign(n=ag.month.map(O.set_index('Month').Bookings))
K['quote_busy'] = dict(busy=float(busy[busy.n >= 150]['Quote Response (minutes)'].median()), quiet=float(busy[busy.n < 100]['Quote Response (minutes)'].median()),
                       busy_months=int((O[O.year >= 2023].Bookings >= 150).sum()), quiet_months=int((O[O.year >= 2023].Bookings < 100).sum()))
K['quote_via_2025'] = {k: float(v) for k, v in B[B.year == 2025].groupby('Booked Via')['Quote Response (minutes)'].median().items()}
K['per_staff'] = {int(y): round(float(v), 2) for y, v in O.groupby('year')['Bookings per Staff Member'].mean().items()}
K['per_staff_peak'] = float(O['Bookings per Staff Member'].max())
four = O[O['Team Size'] == 4]
K['team4'] = dict(since=four.Month.min().strftime('%Y-%m'), months=int(len(four)), avg=round(float(four.Bookings.mean()), 1), lo=int(four.Bookings.min()), hi=int(four.Bookings.max()))
K['per_staff_manual'] = round(float(O[O['Operating Phase'] == 'Manual']['Bookings per Staff Member'].mean()), 2)

# ---------- 5. mix
pk_ = B.groupby('Package').agg(bookings=('val', 'size'), revenue=('val', lambda s: s[B.loc[s.index, 'kept']].sum()), travellers=('Travellers', 'mean'),
                               avg_value=('val', 'mean'))
done = B[B['Travel Month'] < '2025-12-01']
can_p = done.groupby('Package').kept.agg(lambda s: 1 - s.mean())
tot_rev = B.loc[B.kept, 'val'].sum()
K['packages'] = [dict(package=p, bookings=int(r.bookings), revenue=int(r.revenue), rev_share=round(r.revenue / tot_rev, 4), book_share=round(r.bookings / len(B), 4),
                      travellers=round(r.travellers, 2), avg_value=round(r.avg_value), cancel=round(float(can_p[p]), 4))
                 for p, r in pk_.sort_values('revenue', ascending=False).iterrows()]
grp = B.groupby('group').agg(bookings=('val', 'size'), revenue=('val', lambda s: s[B.loc[s.index, 'kept']].sum()))
K['groups'] = {g: dict(book_share=round(r.bookings / len(B), 4), rev_share=round(r.revenue / tot_rev, 4)) for g, r in grp.iterrows()}
ct = B.groupby('Departure City').agg(bookings=('val', 'size'), revenue=('val', lambda s: s[B.loc[s.index, 'kept']].sum()),
                                     hajj=('group', lambda s: (s == 'Hajj').mean()), avg_value=('val', 'mean'))
K['cities'] = [dict(city=c, bookings=int(r.bookings), revenue=int(r.revenue), rev_share=round(r.revenue / tot_rev, 4), book_share=round(r.bookings / len(B), 4),
                    hajj_share=round(float(r.hajj), 4), avg_value=round(r.avg_value)) for c, r in ct.sort_values('revenue', ascending=False).iterrows()]
K['travellers'] = {g: [round(float((s == n).mean()), 4) for n in range(1, 7)] for g, s in B.groupby('group').Travellers}
K['avg_travellers'] = round(float(B.Travellers.mean()), 2)
K['web_share'] = {int(y): round(float(v), 4) for y, v in B.groupby('year')['Booked Via'].apply(lambda s: (s == 'Website').mean()).items()}
K['web_share_vip_2025'] = round(float((B[(B.year == 2025) & (B.Package == 'Hajj VIP')]['Booked Via'] == 'Website').mean()), 4)
K['cancel_rate'] = round(float(1 - done.kept.mean()), 4)
K['cancel_n'] = int((~done.kept).sum()); K['done_n'] = int(len(done))
K['cancelled_value'] = int(done.loc[~done.kept, 'val'].sum())
K['status'] = {k: int(v) for k, v in B['Payment Status'].value_counts().items()}

json.dump(K, open(os.path.join(SITE, 'summary.json'), 'w'), indent=1)
for f in ('qibla_bookings_synthetic.csv', 'qibla_marketing_synthetic.csv', 'qibla_operations_synthetic.csv'):
    shutil.copy(os.path.join(OUT, f), os.path.join(SITE, f)); shutil.copy(os.path.join(OUT, f), os.path.join(TAB, f))
# small tables for Tableau and for download
fc = pd.DataFrame({'Month': pd.date_range('2025-01-01', periods=24, freq='MS').strftime('%Y-%m-%d'),
                   'Actual Bookings': list(actual25.astype(int)) + [''] * 12,
                   'Forecast (Ramadan-aligned)': [round(float(v)) for v in fb] + [round(float(v)) for v in f26],
                   'Forecast (same month last year)': [round(float(v)) for v in fa] + [''] * 12,
                   'Set': ['2025 held out'] * 12 + ['2026 forecast'] * 12})
fc.to_csv(os.path.join(SITE, 'forecast_synthetic.csv'), index=False)
long = []
for i, mth in enumerate(pd.date_range('2025-01-01', periods=24, freq='MS')):
    tag = '2025 held out' if i < 12 else '2026 forecast'
    if i < 12:
        long.append((mth.strftime('%Y-%m-%d'), 'Actual', int(actual25.iloc[i]), tag))
        long.append((mth.strftime('%Y-%m-%d'), 'Same month last year', round(float(fa.iloc[i])), tag))
        long.append((mth.strftime('%Y-%m-%d'), 'Ramadan-aligned forecast', round(float(fb.iloc[i])), tag))
    else:
        long.append((mth.strftime('%Y-%m-%d'), 'Ramadan-aligned forecast', round(float(f26.iloc[i - 12])), tag))
pd.DataFrame(long, columns=['Month', 'Series', 'Bookings', 'Set']).to_csv(os.path.join(TAB, 'forecast_synthetic.csv'), index=False)

if __name__ == '__main__':
    for k in ['rows', 'phases', 'years', 'peak', 'growth_multiple', 'mkt_2025', 'google_peak_cpb', 'google_off_cpb', 'next_pound', 'returning_share', 'paid_share_2025', 'spend_share_2025', 'booking_share_2025', 'team4', 'per_staff_manual',
              'peak_month_by_year', 'hajj', 'holdout', 'forecast26', 'dec_mar_share_2025', 'quote', 'quote_busy', 'quote_via_2025', 'per_staff',
              'packages', 'groups', 'cities', 'avg_travellers', 'web_share', 'web_share_vip_2025', 'cancel_rate', 'all_channels_cancel', 'status']:
        print(k, json.dumps(K[k]))
    for c in PAID:
        d = K['channels'][c]
        print(c, {k: v for k, v in d.items() if k != 'by_year'})
        print('   ', {y: (v['cpb'], v['spend'], v['bookings'], v['value_per_pound']) for y, v in d['by_year'].items()})
