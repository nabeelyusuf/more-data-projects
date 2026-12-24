"""Event study: US-Iran escalation news vs market prices.
Usage: python analyze.py <raw_dir> <site_data_dir> <tableau_data_dir>
Reads raw/daily/*.csv, raw/hourly/*.csv (Yahoo via yfinance) and raw/gdelt/*.json (GDELT DOC 2.0 timelinevolraw)."""
import sys, os, json, glob
import numpy as np
import pandas as pd

RAW, SITE, TAB = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(SITE, exist_ok=True); os.makedirs(TAB, exist_ok=True)
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- events
# source_utc = best-known time of the first credible public report (see walkthrough for sources)
EVENTS = [
    dict(id='E1', key='apr2024', gd='apr2024', kind='Escalation', short='Iran drones on Israel', date='2024-04-13',
         label="Iran's first direct attack on Israel", source_utc='2024-04-13 19:30',
         what='IRGC announces drone and missile launch at Israel (300+ projectiles, nearly all intercepted). Saturday night.'),
    dict(id='E2', key='oct2024', gd='oct2024', kind='Escalation', short='Iran missiles on Israel', date='2024-10-01',
         label="Iran's ballistic-missile barrage on Israel", source_utc='2024-10-01 16:30',
         what='About 180 ballistic missiles fired at Israel on a Tuesday, during US trading hours. US officials had warned that morning.'),
    dict(id='E3', key='jun2025a', gd='jun2025a', kind='Escalation', short='Israel strikes Iran', date='2025-06-13',
         label='Israel strikes Iranian nuclear and military sites', source_utc='2025-06-13 00:30',
         what='Overnight Israeli strikes on Natanz, IRGC commanders and missile sites; start of the 12-day war.'),
    dict(id='E4', key='jun2025b', gd='jun2025b', kind='Escalation', short='US bombs nuclear sites', date='2025-06-21',
         label='US strikes Fordow, Natanz and Isfahan', source_utc='2025-06-22 00:17',
         what='Trump posts at 8:17pm EDT Saturday that US strikes on three nuclear sites are complete.'),
    dict(id='E5', key='feb2026', gd='feb2026', kind='Escalation', short='US-Israel war on Iran', date='2026-02-28',
         label='US and Israel launch war on Iran', source_utc='2026-02-28 06:35',
         what='CENTCOM announces strikes on Iran (Operation Epic Fury), Saturday morning UTC; Hormuz shipping halts within days.'),
    dict(id='E6', key='jul2026', gd='jul2026', kind='Escalation', short='Truce collapses', date='2026-07-07',
         label='Truce collapses after Hormuz tanker attacks', source_utc=None, anchor_utc='2026-07-07 18:00',
         what='Drone hits on three ships in Hormuz (6-7 July), then fresh US strikes; Trump calls the truce a "waste of time".'),
    dict(id='C1', key='jun2025c', gd='jun2025c', kind='Ceasefire', short='12-day war ceasefire', date='2025-06-23',
         label='Trump announces Israel-Iran ceasefire', source_utc='2025-06-23 22:02',
         what='Truth Social post at 6:02pm EDT, hours after Iran fired 14 missiles at a US base in Qatar.'),
    dict(id='C2', key='apr2026', gd='apr2026', kind='Ceasefire', short='Two-week ceasefire', date='2026-04-07',
         label='Two-week US-Iran ceasefire', source_utc='2026-04-07 22:30',
         what='Announced on Truth Social under two hours before the 8pm EDT deadline; Hormuz to reopen.'),
]

ASSETS = {  # ticker: (file stem, name, group, market or None for a mean model, exchange)
    'BZ=F': ('BZ_F', 'Brent crude', 'Oil', None, 'fut'), 'CL=F': ('CL_F', 'WTI crude', 'Oil', None, 'fut'),
    'GC=F': ('GC_F', 'Gold', 'Gold', None, 'fut'),
    '^VIX': ('IDX_VIX', 'VIX', 'Fear gauge (VIX)', None, 'us'),
    'LMT': ('LMT', 'Lockheed Martin', 'Defence', '^GSPC', 'us'), 'NOC': ('NOC', 'Northrop Grumman', 'Defence', '^GSPC', 'us'),
    'RTX': ('RTX', 'RTX', 'Defence', '^GSPC', 'us'), 'GD': ('GD', 'General Dynamics', 'Defence', '^GSPC', 'us'),
    'BA.L': ('BA_L', 'BAE Systems', 'Defence', '^FTSE', 'uk'),
    'DAL': ('DAL', 'Delta', 'Airlines', '^GSPC', 'us'), 'UAL': ('UAL', 'United', 'Airlines', '^GSPC', 'us'),
    'IAG.L': ('IAG_L', 'IAG (British Airways)', 'Airlines', '^FTSE', 'uk'),
    'FRO': ('FRO', 'Frontline (tankers)', 'Tankers', '^GSPC', 'us'),
    'XOM': ('XOM', 'ExxonMobil', 'Oil majors', '^GSPC', 'us'), 'BP.L': ('BP_L', 'BP', 'Oil majors', '^FTSE', 'uk'),
    'SHEL.L': ('SHEL_L', 'Shell', 'Oil majors', '^FTSE', 'uk'),
    '^GSPC': ('IDX_GSPC', 'S&P 500', 'Broad market', None, 'us'), '^FTSE': ('IDX_FTSE', 'FTSE 100', 'Broad market', None, 'uk'),
}
GROUPS = ['Oil', 'Tankers', 'Oil majors', 'Defence', 'Gold', 'Fear gauge (VIX)', 'Broad market', 'Airlines']
CLOSE_LOCAL = {'us': ('America/New_York', 16, 0), 'uk': ('Europe/London', 16, 30), 'fut': ('America/New_York', 17, 0)}
HOURLY_PROXY = {'^GSPC': 'SPY'}  # hourly S&P index bars exist too; use the index itself where present
EST_LEN, EST_GAP, PRE, POST = 120, 10, 5, 10


def stem(t):
    return ASSETS[t][0] if t in ASSETS else t.replace('^', 'IDX_').replace('=', '_').replace('.', '_')


def load_daily(t):
    d = pd.read_csv(os.path.join(RAW, 'daily', stem(t) + '.csv'), index_col=0, parse_dates=True)
    s = d['Close'].astype(float).dropna()
    s = s[s > 0]
    return s[~s.index.duplicated()]


def load_hourly(t):
    p = os.path.join(RAW, 'hourly', stem(t) + '.csv')
    d = pd.read_csv(p, index_col=0)
    d.index = pd.to_datetime(d.index, utc=True)
    s = d['Close'].astype(float).dropna()
    return s[~s.index.duplicated()].sort_index()


daily = {t: load_daily(t) for t in ASSETS}
hourly = {t: load_hourly(t) for t in ASSETS}
print('daily rows', {t: len(s) for t, s in daily.items()})


def ret(s, t):
    if t == '^VIX':
        return np.log(s).diff()          # VIX: log change of the index level
    return s.pct_change()


# ---------------------------------------------------------------- GDELT coverage spikes
GD_SRC = {}


def gdelt_series(name):
    """DOC 2.0 API timeline if we have it; otherwise the same measure rebuilt from GDELT's raw 15-minute event exports"""
    d = None
    for sub, kind in (('gdelt', 'DOC 2.0 API'), ('gdelt_raw', 'raw 15-min event exports')):
        p = os.path.join(RAW, sub, name + '.json')
        if os.path.exists(p):
            x = json.load(open(p, encoding='utf-8'))
            if x.get('timeline') and x['timeline'][0].get('data'):
                d = x; GD_SRC[name] = kind; break
    if d is None:
        return None
    rows = d['timeline'][0]['data']
    g = pd.DataFrame(rows)
    g['ts'] = pd.to_datetime(g['date'], format='%Y%m%dT%H%M%SZ', utc=True)
    g['share'] = g['value'] / g['norm'].replace(0, np.nan)
    return g[['ts', 'value', 'norm', 'share']].dropna()


def find_spike(g, source_ts):
    """First hour where the share of all GDELT articles matching the query is >= 2x the pre-event median and
    >= median + 5 MAD, and stays >= 1.5x median the next hour. Baseline = hours ending 6h before the source time."""
    base = g[g.ts < source_ts - pd.Timedelta(hours=6)]
    med = base.share.median(); mad = (base.share - med).abs().median()
    thr = max(2 * med, med + 5 * mad)
    after = g[g.ts >= source_ts - pd.Timedelta(hours=12)].reset_index(drop=True)
    spike = None
    for i in range(len(after) - 1):
        if after.share[i] >= thr and after.share[i + 1] >= 1.5 * med:
            spike = after.ts[i]; break
    w = g[(g.ts >= source_ts - pd.Timedelta(hours=12)) & (g.ts <= source_ts + pd.Timedelta(hours=36))]
    peak = w.loc[w.share.idxmax()]
    half = None
    if spike is not None:
        aft = w[w.ts >= spike]
        hit = aft[aft.share >= med + 0.5 * (peak.share - med)]
        half = hit.ts.iloc[0] if len(hit) else None
    return dict(base_share=med, thr=thr, spike=spike, peak=peak.ts, peak_share=peak.share, peak_x=peak.share / med, half=half)


ev_rows, cov_rows = [], []
for e in EVENTS:
    src = pd.Timestamp(e['source_utc'] or e['anchor_utc'], tz='UTC')   # anchor: where to look when no report time was found
    g = gdelt_series(e['gd'])
    e['src_ts'] = pd.Timestamp(e['source_utc'], tz='UTC') if e['source_utc'] else None
    if g is not None:
        s = find_spike(g, src)
        if s['base_share'] > 0.08:
            # Iran was already over 8% of all coverage (mid-war): the share cannot jump, so the spike is not informative
            e['gd_status'] = 'saturated'; s['spike'] = None
        e.update(s)
        # GDELT stamps each hour bin by its start; the coverage is visible by the end of that bin
        binw = g.ts.diff().median()
        e['bin_min'] = int(binw.total_seconds() / 60)
        e["t0"] = s["spike"] if s["spike"] is not None else src  # start of the first elevated bin
        for _, r in g.iterrows():
            cov_rows.append(dict(event=e['id'], ts=r.ts, hours=(r.ts - e['t0']).total_seconds() / 3600, share=r.share,
                                 x_base=r.share / s['base_share'], articles=int(r.value)))
    else:
        e.update(spike=None, peak=None, half=None, base_share=np.nan, peak_x=np.nan)
        e['t0'] = src
    print(e['id'], e['short'], 'source', src, 'gdelt spike', e.get('spike'), 'peak', e.get('peak'), 'x', round(e.get('peak_x', np.nan), 1))
cov = pd.DataFrame(cov_rows)
# cross-check: where both exist, compare the DOC API spike with the raw-export spike for the same event
XCHK = {}
for e in EVENTS:
    pr = os.path.join(RAW, 'gdelt_raw', e['gd'] + '.json')
    if GD_SRC.get(e['gd']) == 'DOC 2.0 API' and os.path.exists(pr):
        x = json.load(open(pr))['timeline'][0]['data']
        g2 = pd.DataFrame(x); g2['ts'] = pd.to_datetime(g2['date'], format='%Y%m%dT%H%M%SZ', utc=True)
        g2['share'] = g2['value'] / g2['norm'].replace(0, np.nan)
        s2 = find_spike(g2.dropna(), e['src_ts'])
        if s2['spike'] is not None and e.get('spike') is not None:
            XCHK[e['id']] = dict(doc=e['spike'].isoformat(), raw=s2['spike'].isoformat(), lag_min=(s2['spike'] - e['spike']).total_seconds() / 60)
print('cross-check', XCHK)


# ---------------------------------------------------------------- daily event study
def close_utc(day, exch):
    tz, h, m = CLOSE_LOCAL[exch]
    return pd.Timestamp(day.year, day.month, day.day, h, m, tz=tz).tz_convert('UTC')


def day0_index(idx, t0, exch):
    for i, d in enumerate(idx):
        if close_utc(d, exch) > t0:
            return i
    return None


def ols(y, x):
    X = np.column_stack([np.ones(len(x)), x])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ b
    return b, resid.std(ddof=2)


ar_rows, car_rows = [], []
for e in EVENTS:
    for t, (_, name, grp, mkt, exch) in ASSETS.items():
        r = ret(daily[t], t).dropna()
        i0 = day0_index(r.index, e['t0'], exch)
        if i0 is None or i0 - EST_GAP - EST_LEN < 0 or i0 + POST >= len(r):
            continue
        est = r.iloc[i0 - EST_GAP - EST_LEN:i0 - EST_GAP]
        win = r.iloc[i0 - PRE:i0 + POST + 1]
        if mkt:
            rm = ret(daily[mkt], mkt).dropna()
            j = pd.concat([est, rm], axis=1, join='inner').dropna()
            (a, b), sig = ols(j.iloc[:, 0].values, j.iloc[:, 1].values)
            mw = rm.reindex(win.index)
            ar = win - (a + b * mw.fillna(0))
            model = 'market'
        else:
            a, b, sig = est.mean(), 0.0, est.std(ddof=1)
            ar = win - a
            model = 'mean'
        days = np.arange(-PRE, POST + 1)
        for k, (d, v) in enumerate(ar.items()):
            ar_rows.append(dict(event=e['id'], asset=t, name=name, group=grp, day=int(days[k]), date=d.date().isoformat(),
                                ret=float(win.iloc[k]), ar=float(v), sigma=sig, beta=b, model=model))
arf = pd.DataFrame(ar_rows)
arf['car'] = arf.sort_values('day').groupby(['event', 'asset']).ar.cumsum()  # CAR from day -5
print('AR rows', len(arf))


def window_car(df, lo, hi):
    w = df[(df.day >= lo) & (df.day <= hi)]
    g = w.groupby(['event', 'asset']).agg(car=('ar', 'sum'), sigma=('sigma', 'first'), n=('ar', 'size'), group=('group', 'first'), name=('name', 'first'))
    g['t'] = g.car / (g.sigma * np.sqrt(g.n))
    return g.reset_index()


# group portfolios: equal-weight average of member ARs in event time; sigma from the same average over the estimation window
def group_est_sigma(e, grp):
    series = []
    for t, (_, name, g, mkt, exch) in ASSETS.items():
        if g != grp:
            continue
        r = ret(daily[t], t).dropna()
        i0 = day0_index(r.index, e['t0'], exch)
        if i0 is None or i0 - EST_GAP - EST_LEN < 0:
            continue
        est = r.iloc[i0 - EST_GAP - EST_LEN:i0 - EST_GAP]
        if mkt:
            rm = ret(daily[mkt], mkt).dropna()
            j = pd.concat([est, rm], axis=1, join='inner').dropna()
            (a, b), _ = ols(j.iloc[:, 0].values, j.iloc[:, 1].values)
            res = (j.iloc[:, 0] - a - b * j.iloc[:, 1]).values
        else:
            res = (est - est.mean()).values
        series.append(res[-EST_LEN:] if len(res) >= EST_LEN else res)
    n = min(len(s) for s in series)
    return np.mean([s[-n:] for s in series], axis=0).std(ddof=1)


gar = arf.groupby(['event', 'group', 'day']).ar.mean().reset_index()
gar['car'] = gar.sort_values('day').groupby(['event', 'group']).ar.cumsum()
gsig = {(e['id'], g): group_est_sigma(e, g) for e in EVENTS for g in GROUPS}
gar['sigma'] = [gsig[(a, b)] for a, b in zip(gar.event, gar.group)]
# CAR re-based so that day -1 close = 0 (the move from just before the news)
base = gar[gar.day == -1].set_index(['event', 'group']).car
gar['car_from_pre'] = gar.car - [base[(a, b)] for a, b in zip(gar.event, gar.group)]
# 95% band on the re-based path: +-1.96 sigma sqrt(days since day -1)
gar['band'] = [1.96 * s * np.sqrt(max(d + 1, 0)) if d >= 0 else 1.96 * s * np.sqrt(-d - 1) for s, d in zip(gar.sigma, gar.day)]


def gwin(lo, hi):
    w = gar[(gar.day >= lo) & (gar.day <= hi)].groupby(['event', 'group']).agg(car=('ar', 'sum'), sigma=('sigma', 'first'), n=('ar', 'size')).reset_index()
    w['t'] = w.car / (w.sigma * np.sqrt(w.n))
    return w


g01, gpre, g010, g0 = gwin(0, 1), gwin(-5, -1), gwin(0, 10), gwin(0, 0)
gsum = g0[['event', 'group', 'car', 't']].rename(columns={'car': 'car_0', 't': 't_0'})
for nm, w in [('01', g01), ('pre', gpre), ('010', g010)]:
    gsum = gsum.merge(w[['event', 'group', 'car', 't']].rename(columns={'car': 'car_' + nm, 't': 't_' + nm}), on=['event', 'group'])
for k in (1, 3, 10):
    gsum = gsum.merge(gwin(0, k)[['event', 'group', 'car']].rename(columns={'car': f'cum_{k}'}), on=['event', 'group'], how='left')
print(gsum.round(3).to_string())

# bootstrap 95% interval for the mean escalation CAR[0,1] per group (resampling events)
boot = []
for grp in GROUPS:
    v = gsum[(gsum.group == grp) & gsum.event.str.startswith('E')].car_01.values
    bs = [rng.choice(v, len(v), replace=True).mean() for _ in range(5000)]
    v2 = gsum[(gsum.group == grp) & gsum.event.str.startswith('C')].car_01.values
    boot.append(dict(group=grp, mean_car01=v.mean(), lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), n=len(v),
                     pos=int((v > 0).sum()), mean_pre=gsum[(gsum.group == grp) & gsum.event.str.startswith('E')].car_pre.mean(),
                     cease_car01=v2.mean() if len(v2) else np.nan))
boot = pd.DataFrame(boot)
print(boot.round(4).to_string())


# ---------------------------------------------------------------- hourly reaction timing
def hourly_reaction(t, e):
    s = hourly[t]
    t0 = e['t0']
    r = s.pct_change() if t != '^VIX' else np.log(s).diff()
    gap = s.index.to_series().diff() > pd.Timedelta(minutes=90)
    df = pd.DataFrame({'r': r, 'gap': gap}).dropna()
    est = df[(df.index < t0 - pd.Timedelta(days=14)) & (df.index >= t0 - pd.Timedelta(days=104))]
    if len(est) < 200:
        return None
    sd_in = est[~est.gap].r.std(); sd_gap = est[est.gap].r.std()
    end = s.index.to_series().shift(-1)  # not used; bar end = start + 60m (US cash first bar 9:30-10:30)
    bars = df[(df.index + pd.Timedelta(minutes=60) > t0) & (df.index <= t0 + pd.Timedelta(days=5))].copy()
    if bars.empty:
        return None
    bars['z'] = bars.r / np.where(bars.gap, sd_gap, sd_in)
    bars['end'] = bars.index + pd.Timedelta(minutes=60)
    first_bar = bars.iloc[0]
    hit = bars[bars.z.abs() > 2]
    pre = s[s.index + pd.Timedelta(minutes=60) <= t0]
    p_pre = pre.iloc[-1] if len(pre) else np.nan
    out = dict(event=e['id'], asset=t, group=ASSETS[t][2], name=ASSETS[t][1],
               first_open_h=max((first_bar.end - t0).total_seconds() / 3600, 0),
               sd_hourly=sd_in, sd_gap=sd_gap)
    if len(hit):
        h = hit.iloc[0]
        out.update(move_h=max((h.end - t0).total_seconds() / 3600, 0), move_z=float(h.z), move_ret=float(h.r),
                   move_time=h.end.isoformat(), bars_waited=int((bars.index <= hit.index[0]).sum()))
    else:
        out.update(move_h=np.nan, move_z=np.nan, move_ret=np.nan, move_time=None, bars_waited=np.nan)
    # cumulative move from the last price before the news, over the first 24h after t0
    fb = first_bar.name
    w24 = s[(s.index >= fb) & (s.index <= fb + pd.Timedelta(hours=24))]
    if len(w24) and p_pre == p_pre:
        cm = (w24 / p_pre - 1) if t != '^VIX' else np.log(w24 / p_pre)
        pk_ts = cm.abs().idxmax(); pk = float(cm.loc[pk_ts])
        out.update(max24=pk, max24_h=(pk_ts + pd.Timedelta(minutes=60) - t0).total_seconds() / 3600, p_pre=float(p_pre))
        # round trip: first close after the peak that is back at (or beyond) the pre-news price
        later = s[(s.index > pk_ts) & (s.index <= t0 + pd.Timedelta(days=45))]
        lc = (later / p_pre - 1) if t != '^VIX' else np.log(later / p_pre)
        back = lc[np.sign(pk) * lc <= 0]
        out['roundtrip_h'] = (back.index[0] + pd.Timedelta(minutes=60) - t0).total_seconds() / 3600 if len(back) else np.nan
        for dd in (1, 3, 10):
            x = s[s.index + pd.Timedelta(minutes=60) <= t0 + pd.Timedelta(days=dd) + (fb - t0 if fb > t0 else pd.Timedelta(0))]
            out[f'chg_{dd}d'] = float(x.iloc[-1] / p_pre - 1) if len(x) else np.nan
            out[f'kept_{dd}d'] = out[f'chg_{dd}d'] / pk if pk else np.nan
    return out


react = pd.DataFrame([x for e in EVENTS for t in ASSETS if (x := hourly_reaction(t, e))])
print(react[['event', 'asset', 'first_open_h', 'move_h', 'move_z', 'max24']].round(2).to_string())

# hourly paths around each event (for the zoom charts): % change vs last price before t0, -24h..+96h
path_rows = []
SHOW = ['BZ=F', 'GC=F', '^GSPC', 'LMT', 'BA.L', 'IAG.L', 'UAL', 'FRO', '^FTSE', '^VIX']
for e in EVENTS:
    t0 = e['t0']
    for t in SHOW:
        s = hourly[t]
        pre = s[s.index + pd.Timedelta(minutes=60) <= t0]
        if not len(pre):
            continue
        p = pre.iloc[-1]
        w = s[(s.index >= t0 - pd.Timedelta(hours=36)) & (s.index <= t0 + pd.Timedelta(hours=120))]
        for ts, v in w.items():
            end = ts + pd.Timedelta(minutes=60)
            path_rows.append(dict(event=e['id'], asset=t, name=ASSETS[t][1], hours=round((end - t0).total_seconds() / 3600, 2),
                                  ts=end.isoformat(), chg=float(v / p - 1) if t != '^VIX' else float(v / p - 1)))
paths = pd.DataFrame(path_rows)

# ---------------------------------------------------------------- fade: share of the day-0 move left after 1, 3, 10 days
fade = gsum[['event', 'group', 'car_0', 'cum_1', 'cum_3', 'cum_10']].copy()
for k in ('1', '3', '10'):
    fade['kept_' + k] = fade['cum_' + k] / fade.car_0
print(fade.round(3).to_string())

# ---------------------------------------------------------------- long daily timeline (indexed) for context
tl = pd.DataFrame({t: daily[t] for t in ['BZ=F', '^GSPC', 'GC=F', 'LMT', 'BA.L', '^FTSE', '^VIX']}).loc['2024-01-02':]
tl = tl.ffill()
defence = pd.concat(sort=True, objs=[daily[t].loc['2024-01-02':] / daily[t].loc['2024-01-02':].iloc[0] for t in ['LMT', 'NOC', 'RTX', 'GD', 'BA.L']], axis=1).ffill().mean(axis=1)
airl = pd.concat(sort=True, objs=[daily[t].loc['2024-01-02':] / daily[t].loc['2024-01-02':].iloc[0] for t in ['DAL', 'UAL', 'IAG.L']], axis=1).ffill().mean(axis=1)

# ---------------------------------------------------------------- outputs
def iso(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else pd.Timestamp(x).isoformat()


evj = []
for e in EVENTS:
    evj.append(dict(id=e['id'], kind=e['kind'], gdelt_source=GD_SRC.get(e['gd']), bin_min=e.get('bin_min'), short=e['short'], label=e['label'], date=e['date'], what=e['what'],
                    source_utc=iso(e['src_ts']), gd_status=e.get('gd_status'), spike_utc=iso(e.get('spike')), t0_utc=iso(e['t0']), peak_utc=iso(e.get('peak')),
                    half_utc=iso(e.get('half')), peak_x=None if pd.isna(e.get('peak_x')) else round(float(e['peak_x']), 1),
                    base_share=None if pd.isna(e.get('base_share')) else float(e['base_share'])))
summary = dict(events=evj, boot=boot.round(5).to_dict('records'), crosscheck=XCHK)
json.dump(summary, open(os.path.join(SITE, 'summary.json'), 'w'), indent=1, default=float)

r4 = lambda df: df.round(5)
r4(gar).to_csv(os.path.join(SITE, 'car_groups.csv'), index=False)
r4(gsum).to_csv(os.path.join(SITE, 'car_summary.csv'), index=False)
r4(react).to_csv(os.path.join(SITE, 'reaction.csv'), index=False)
r4(fade).to_csv(os.path.join(SITE, 'fade.csv'), index=False)
paths['chg'] = paths.chg.round(5)
paths.to_csv(os.path.join(SITE, 'hourly_paths.csv'), index=False)
cov2 = cov[(cov.hours >= -36) & (cov.hours <= 120)].copy()
cov2[['event', 'hours', 'share', 'x_base', 'articles']].round(5).to_csv(os.path.join(SITE, 'coverage.csv'), index=False)
tlo = pd.DataFrame({'date': tl.index.date, 'brent': tl['BZ=F'].round(2), 'sp500': tl['^GSPC'].round(1), 'gold': tl['GC=F'].round(1),
                    'vix': tl['^VIX'].round(2), 'defence_idx': (defence.reindex(tl.index).ffill() * 100).round(2),
                    'airlines_idx': (airl.reindex(tl.index).ffill() * 100).round(2)})
tlo.to_csv(os.path.join(SITE, 'daily_context.csv'), index=False)
r4(arf).to_csv(os.path.join(TAB, 'abnormal_returns.csv'), index=False)
print('written')
