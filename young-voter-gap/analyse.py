"""Young people and UK voting: clean -> analyse -> write the numbers the page, Tableau and Power BI use.

Run:  python analyse.py <raw_dir> <out_root>
  raw_dir  = projects/voting/raw  (downloaded, untrusted: parsed as data only)
  out_root = data-demo folder (writes site/voting/data, tableau/voting_data)

Non-partisan by design: no party vote columns are read or written anywhere.
"""
import csv, json, os, re, sys, html, statistics as st
import openpyxl

RAW, ROOT = sys.argv[1], sys.argv[2]
SITE = os.path.join(ROOT, 'results')
TAB = os.path.join(ROOT, 'tableau')
for d in (SITE, TAB):
    os.makedirs(d, exist_ok=True)
R = lambda f: os.path.join(RAW, f)
log = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); log.append(s)

def write_csv(path, rows, cols):
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh); w.writerow(cols)
        for r in rows: w.writerow([r[c] for c in cols])

# ---------------------------------------------------------------- 1. turnout by age (Ipsos How Britain Voted)
AGES = ['18-24', '25-34', '35-44', '45-54', '55-64', '65+']

def html_tables(path):
    t = open(path, encoding='utf8', errors='replace').read()
    out = []
    for tb in re.findall(r'<table.*?</table>', t, flags=re.S):
        rows = []
        for r in re.findall(r'<tr.*?</tr>', tb, flags=re.S):
            cells = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', c))).strip()
                     for c in re.findall(r'<t[dh].*?</t[dh]>', r, flags=re.S)]
            rows.append(cells)
        out.append(rows)
    return out

def num(s):
    return int(re.sub(r'[^0-9]', '', s))

def first_block(rows, labels, col):
    """First occurrence of each label (the all-adults age block comes before men/women blocks)."""
    got = {}
    for r in rows:
        if r and r[0] in labels and r[0] not in got:
            got[r[0]] = num(r[col])
    return got

# column index of the turnout figure in each page's table (checked by eye against the page text)
#   base: 'registered' = % of registered electors; 'adults' = % of all adults 18+ (includes the unregistered)
SPEC = {
    1997: ('ipsos_how-britain-voted-1997.html', 10, 'Total', 'registered'),
    2001: ('ipsos_how-britain-voted-2001.html', 10, 'Total', 'registered'),
    2005: ('ipsos_how-britain-voted-2005.html', 12, 'All', 'registered'),
    2010: ('ipsos_how-britain-voted-2010.html', 6, 'All', 'registered'),
    2015: ('ipsos_how-britain-voted-2015.html', 8, 'All', 'registered'),
    2017: ('ipsos_how-britain-voted-2017-election.html', 7, 'All', 'adults'),
    2019: ('ipsos_how-britain-voted-2019-election.html', 6, 'All', 'adults'),
}
age_rows = []
for yr, (f, col, alllab, base) in SPEC.items():
    rows = [r for tb in html_tables(R(f)) for r in tb]
    got = first_block(rows, set(AGES) | {alllab}, col)
    assert all(a in got for a in AGES), (yr, got)
    for a in AGES + [alllab]:
        age_rows.append(dict(election=yr, age_group='All adults' if a == alllab else a, turnout_pct=got[a], base=base))
# 2017 also published on the registered base (column 8): keep it, it shows the registration effect
rows17 = [r for tb in html_tables(R(SPEC[2017][0])) for r in tb]
reg17 = first_block(rows17, set(AGES) | {'All'}, 8)
# 2024: Ipsos spreadsheet, turnout column (% of all adults)
wb = openpyxl.load_workbook(R('ipsos_hbv_2024.xlsx'), data_only=True)
ws = wb.active
hdr_row = None; got24 = {}
for r in ws.iter_rows(values_only=True):
    vals = list(r)
    if 'Turnout' in vals and hdr_row is None:
        hdr_row = vals; tcol = vals.index('Turnout'); continue
    if hdr_row and vals[0] in (AGES + ['All']) and vals[0] not in got24:
        got24[vals[0]] = int(vals[tcol])
assert all(a in got24 for a in AGES)
for a in AGES + ['All']:
    age_rows.append(dict(election=2024, age_group='All adults' if a == 'All' else a, turnout_pct=got24[a], base='adults'))
# official (registered-base) Ipsos alt for 2017
reg17_rows = [dict(election=2017, age_group='All adults' if a == 'All' else a, turnout_pct=reg17[a], base='registered')
              for a in AGES + ['All']]

order = {a: i for i, a in enumerate(AGES + ['All adults'])}
age_rows.sort(key=lambda r: (r['election'], order[r['age_group']]))
for r in age_rows:
    r['age_order'] = order[r['age_group']] + 1
write_csv(os.path.join(SITE, 'turnout_by_age.csv'), age_rows, ['election', 'age_group', 'age_order', 'turnout_pct', 'base'])
say('Ipsos turnout by age rows:', len(age_rows))
gap = {}
for yr in sorted({r['election'] for r in age_rows}):
    d = {r['age_group']: r['turnout_pct'] for r in age_rows if r['election'] == yr}
    gap[yr] = dict(young=d['18-24'], old=d['65+'], all=d['All adults'], gap=d['65+'] - d['18-24'],
                   ratio=round(d['18-24'] / d['65+'], 3), base=SPEC.get(yr, (0, 0, 0, 'adults'))[3])
    say(f'  {yr}: 18-24 {d["18-24"]}%  65+ {d["65+"]}%  gap {gap[yr]["gap"]}  all {d["All adults"]}%')
say('  2017 registered base: 18-24', reg17['18-24'], '65+', reg17['65+'], 'all', reg17['All'])
# change 2019 -> 2024 by age (same base: all adults)
chg = []
for a in AGES + ['All adults']:
    v19 = next(r['turnout_pct'] for r in age_rows if r['election'] == 2019 and r['age_group'] == a)
    v24 = next(r['turnout_pct'] for r in age_rows if r['election'] == 2024 and r['age_group'] == a)
    chg.append(dict(age_group=a, age_order=order[a] + 1, t2019=v19, t2024=v24, change=v24 - v19))
write_csv(os.path.join(SITE, 'age_change_2019_2024.csv'), chg, ['age_group', 'age_order', 't2019', 't2024', 'change'])
for c in chg: say(f'  change {c["age_group"]}: {c["t2019"]} -> {c["t2024"]} ({c["change"]:+d})')

# ---------------------------------------------------------------- 2. national turnout series (HoC Library)
wb = openpyxl.load_workbook(R('general-elections-and-governments.xlsx'), data_only=True)
ws = wb['5. Turnout']
nat = []
for r in ws.iter_rows(values_only=True):
    if r[0] is None: continue
    lab = str(r[0])
    if re.fullmatch(r'\d{4}[FO]?', lab) and isinstance(r[5], (int, float)):
        y = int(lab[:4])
        if y >= 1945:
            nat.append(dict(election=lab.replace('1974F', 'Feb 1974').replace('1974O', 'Oct 1974'),
                            year=y + (0.5 if lab == '1974O' else 0), turnout_pct=round(r[5] * 100, 1)))

def results(path):
    return list(csv.DictReader(open(path, encoding='utf-8-sig')))
ge24 = results(R('HoC-GE2024-results-by-constituency.csv'))
ge19 = results(R('HoC-GE2019-results-by-constituency.csv'))
E24 = sum(int(x['Electorate']) for x in ge24); V24 = sum(int(x['Valid votes']) for x in ge24)
E19 = sum(int(x['Electorate']) for x in ge19); V19 = sum(int(x['Valid votes']) for x in ge19)
t24 = V24 / E24; t19 = V19 / E19
assert abs(round(t19 * 100, 1) - nat[-1]['turnout_pct']) < 0.05, (t19, nat[-1])   # file agrees with the series
nat.append(dict(election='2024', year=2024, turnout_pct=round(t24 * 100, 1)))
for i, r in enumerate(nat): r['order'] = i + 1
write_csv(os.path.join(SITE, 'national_turnout.csv'), nat, ['election', 'year', 'order', 'turnout_pct'])
lower = [r for r in nat if r['turnout_pct'] < round(t24 * 100, 1)]
say(f'UK turnout 2019 {t19:.4f} ({V19:,} of {E19:,}); 2024 {t24:.4f} ({V24:,} of {E24:,}); drop {100*(t19-t24):.1f} pts;'
    f' votes fell {V19-V24:,}; electorate rose {E24-E19:,}; elections since 1945 lower than 2024: {[r["election"] for r in lower]}')

# ---------------------------------------------------------------- 3. constituencies, England and Wales
pop = {}
for r in csv.DictReader(open(R('ons_pcon_age_mid2024.csv'), encoding='utf-8-sig')):
    pop.setdefault(r['GEOGRAPHY_CODE'], {'name': r['GEOGRAPHY_NAME']})[r['C_AGE']] = int(r['OBS_VALUE'])
    assert r['DATE_NAME'] == '2024'
cent = {f['attributes']['PCON24CD']: f['attributes'] for f in json.load(open(R('pcon24_centroids.json')))['features']}
seats = []
for x in ge24:
    code = x['ONS ID']
    if x['Country name'] not in ('England', 'Wales'): continue
    p = pop[code]
    adults = p['202'] - p['204']                       # 16+ minus 16-17 = 18+
    young = p['205']                                   # 18-24
    E, V = int(x['Electorate']), int(x['Valid votes'])
    seats.append(dict(code=code, constituency=x['Constituency name'], region=x['Region name'], country=x['Country name'],
                      lat=round(cent[code]['LAT'], 4), lon=round(cent[code]['LONG'], 4),
                      population=p['200'], adults_18plus=adults, young_18_24=young,
                      age_25_49=p['207'], age_50_64=p['208'], age_65plus=p['209'],
                      electorate=E, valid_votes=V,
                      turnout_pct=round(100 * V / E, 2),
                      young_share_pct=round(100 * young / adults, 2),
                      electors_per_100_adults=round(100 * E / adults, 1)))
assert len(seats) == 575
say('E&W seats:', len(seats))

tw = [s['turnout_pct'] for s in seats]; ys = [s['young_share_pct'] for s in seats]
med_t, med_y = st.median(tw), st.median(ys)
EWE = sum(s['electorate'] for s in seats); EWV = sum(s['valid_votes'] for s in seats)
EWY = sum(s['young_18_24'] for s in seats); EWA = sum(s['adults_18plus'] for s in seats)
ew_t = 100 * EWV / EWE; ew_y = 100 * EWY / EWA

def pearson(a, b):
    ma, mb = st.mean(a), st.mean(b)
    num_ = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return num_ / (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
r_ty = pearson(ys, tw)
r_ry = pearson(ys, [s['electors_per_100_adults'] for s in seats])
say(f'median turnout {med_t:.2f}  median young share {med_y:.2f}  E&W turnout {ew_t:.2f}  E&W young share {ew_y:.2f}  r(young share, turnout) {r_ty:.3f}  r(young share, electors/100 adults) {r_ry:.3f}')

# Priority rule (decided before looking at the ranking): above-median young share AND below-median turnout,
# ranked by the number of 18-24 year olds living there (people a drive could reach).
for s in seats:
    hi_y = s['young_share_pct'] > med_y; lo_t = s['turnout_pct'] < med_t
    s['group'] = ('Many young adults, low turnout' if hi_y and lo_t else
                  'Many young adults, higher turnout' if hi_y else
                  'Fewer young adults, low turnout' if lo_t else 'Fewer young adults, higher turnout')
    s['priority'] = 1 if (hi_y and lo_t) else 0
pri = sorted([s for s in seats if s['priority']], key=lambda s: -s['young_18_24'])
for i, s in enumerate(sorted(seats, key=lambda s: (-s['priority'], -s['young_18_24']))):
    s['priority_rank'] = i + 1 if s['priority'] else ''
grp = {}
for s in seats:
    g = grp.setdefault(s['group'], dict(group=s['group'], seats=0, young=0, adults=0, electorate=0, votes=0))
    g['seats'] += 1; g['young'] += s['young_18_24']; g['adults'] += s['adults_18plus']
    g['electorate'] += s['electorate']; g['votes'] += s['valid_votes']
groups = []
for g in grp.values():
    groups.append(dict(group=g['group'], seats=g['seats'], young_18_24=g['young'],
                       share_of_all_young_pct=round(100 * g['young'] / EWY, 1),
                       turnout_pct=round(100 * g['votes'] / g['electorate'], 1),
                       young_share_pct=round(100 * g['young'] / g['adults'], 1)))
groups.sort(key=lambda g: ['Many young adults, low turnout', 'Many young adults, higher turnout',
                           'Fewer young adults, low turnout', 'Fewer young adults, higher turnout'].index(g['group']))
for g in groups: say('  group', g)
top = pri[:20]
topN = 50
first_wave = pri[:topN]
fw_young = sum(s['young_18_24'] for s in first_wave)
fw_t = 100 * sum(s['valid_votes'] for s in first_wave) / sum(s['electorate'] for s in first_wave)
fw_reg = 100 * sum(s['electorate'] for s in first_wave) / sum(s['adults_18plus'] for s in first_wave)
say(f'priority seats {len(pri)}; first wave top {topN}: young {fw_young:,} = {100*fw_young/EWY:.1f}% of E&W 18-24s from {100*topN/575:.1f}% of seats; turnout {fw_t:.1f}%; electors per 100 adults {fw_reg:.1f}')
for s in top: say('  ', s['priority_rank'], s['constituency'], s['region'], s['young_18_24'], s['young_share_pct'], s['turnout_pct'], s['electors_per_100_adults'])
ew_reg = 100 * EWE / EWA
say(f'E&W electors per 100 adults {ew_reg:.1f}')
# lowest / highest turnout seats (context)
lo = sorted(seats, key=lambda s: s['turnout_pct'])[:5]; hi = sorted(seats, key=lambda s: -s['turnout_pct'])[:5]
say('lowest turnout', [(s['constituency'], s['turnout_pct']) for s in lo])
say('highest turnout', [(s['constituency'], s['turnout_pct']) for s in hi])
# regional view
regs = {}
for s in seats:
    g = regs.setdefault(s['region'], dict(region=s['region'], seats=0, young=0, adults=0, electorate=0, votes=0, pri=0, pri_young=0))
    g['seats'] += 1; g['young'] += s['young_18_24']; g['adults'] += s['adults_18plus']; g['electorate'] += s['electorate']
    g['votes'] += s['valid_votes']; g['pri'] += s['priority']; g['pri_young'] += s['young_18_24'] * s['priority']
region_rows = [dict(region=g['region'], seats=g['seats'], priority_seats=g['pri'], young_18_24=g['young'],
                    young_in_priority=g['pri_young'], turnout_pct=round(100 * g['votes'] / g['electorate'], 1),
                    young_share_pct=round(100 * g['young'] / g['adults'], 1)) for g in regs.values()]
region_rows.sort(key=lambda r: -r['young_in_priority'])
for r in region_rows: say('  region', r)

cols = ['code', 'constituency', 'region', 'country', 'lat', 'lon', 'population', 'adults_18plus', 'young_18_24',
        'age_25_49', 'age_50_64', 'age_65plus', 'electorate', 'valid_votes', 'turnout_pct', 'young_share_pct',
        'electors_per_100_adults', 'group', 'priority', 'priority_rank']
seats.sort(key=lambda s: s['code'])
write_csv(os.path.join(SITE, 'constituencies.csv'), seats, cols)
write_csv(os.path.join(SITE, 'groups.csv'), groups, list(groups[0].keys()))
write_csv(os.path.join(SITE, 'regions.csv'), region_rows, list(region_rows[0].keys()))

# simplified boundaries for the page map: keep code + rounded coords only
gj = json.load(open(R('pcon24_buc.geojson')))
feats = []
for f in gj['features']:
    feats.append({'type': 'Feature', 'properties': {'code': f['properties']['PCON24CD']}, 'geometry': f['geometry']})
assert len(feats) == 575
json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(SITE, 'boundaries.geojson'), 'w'), separators=(',', ':'))

summary = dict(
    t2019=round(100 * t19, 1), t2024=round(100 * t24, 1), drop_pts=round(100 * (t19 - t24), 1),
    votes2019=V19, votes2024=V24, electorate2019=E19, electorate2024=E24,
    lowest_since=[r['election'] for r in lower],
    age_gap=gap, reg2017=dict(young=reg17['18-24'], old=reg17['65+'], all=reg17['All']),
    young24=got24['18-24'], old24=got24['65+'], all24=got24['All'],
    ew=dict(seats=575, young=EWY, adults=EWA, young_share=round(ew_y, 1), turnout=round(ew_t, 1),
            electors_per_100=round(ew_reg, 1), median_turnout=round(med_t, 2), median_young_share=round(med_y, 2),
            r_young_turnout=round(r_ty, 2), r_young_register=round(r_ry, 2)),
    priority=dict(seats=len(pri), young=sum(s['young_18_24'] for s in pri),
                  share=round(100 * sum(s['young_18_24'] for s in pri) / EWY, 1)),
    first_wave=dict(n=topN, young=fw_young, share=round(100 * fw_young / EWY, 1), turnout=round(fw_t, 1),
                    electors_per_100=round(fw_reg, 1), top3=[s['constituency'] for s in pri[:3]]),
    lowest_turnout=[(s['constituency'], s['turnout_pct']) for s in lo],
)
json.dump(summary, open(os.path.join(SITE, 'summary.json'), 'w'), indent=1)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'analyse.log'), 'w', encoding='utf-8').write('\n'.join(log))
say('wrote', SITE)
