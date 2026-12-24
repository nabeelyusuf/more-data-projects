"""Step 2. Join the tidy tables, compute every number the page, Tableau and Power BI use.
  python analyse.py <project folder> <site data folder> <tableau data folder>
Inputs: work/venues.csv, work/spend_national.csv, work/spend_by_age.csv, work/visits_by_age.csv,
        work/fhrs_name_counts.csv (from clean_*.py) and raw/nomis_pop.csv (ONS mid-year population, Nomis NM_2002_1)."""
import csv, json, os, sys, collections

P, SITE, TAB = sys.argv[1], sys.argv[2], sys.argv[3]
W = os.path.join(P, 'work')
rd = lambda f: list(csv.DictReader(open(os.path.join(W, f), encoding='utf-8')))
os.makedirs(SITE, exist_ok=True)
os.makedirs(TAB, exist_ok=True)


def write(name, rows, folders=(SITE, TAB)):
    for d in folders:
        with open(os.path.join(d, name), 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


H = {}
# ---------- 1. venues (ONS UK Business Counts) ----------
ven = rd('venues.csv')
for r in ven:
    r['year'] = int(r['year']); r['count'] = int(r['count']); r['index_2010'] = float(r['index_2010'])
write('venues.csv', ven)
V = {(r['area'], r['venue_type'], r['unit'], r['year']): r['count'] for r in ven}
S = 'Sites (local units)'
for area, key in (('London', 'ldn'), ('United Kingdom', 'uk')):
    for vt, k in (('Licensed clubs', 'clubs'), ('Pubs and bars', 'pubs'), ('Licensed restaurants', 'rest'),
                  ('Cafes and unlicensed restaurants', 'cafe')):
        a, b, c = V[(area, vt, S, 2010)], V[(area, vt, S, 2019)], V[(area, vt, S, 2026)]
        H[f'{key}_{k}'] = dict(y2010=a, y2019=b, y2026=c, chg_2010_2026=round(c / a - 1, 4),
                               chg_2010_2019=round(b / a - 1, 4), chg_2019_2026=round(c / b - 1, 4))
H['ldn_rest_per_club_2010'] = round(V[('London', 'Licensed restaurants', S, 2010)] / V[('London', 'Licensed clubs', S, 2010)], 1)
H['ldn_rest_per_club_2026'] = round(V[('London', 'Licensed restaurants', S, 2026)] / V[('London', 'Licensed clubs', S, 2026)], 1)
H['uk_clubs_lost'] = V[('United Kingdom', 'Licensed clubs', S, 2010)] - V[('United Kingdom', 'Licensed clubs', S, 2026)]
H['ldn_clubs_lost'] = V[('London', 'Licensed clubs', S, 2010)] - V[('London', 'Licensed clubs', S, 2026)]
H['ldn_rest_gained'] = V[('London', 'Licensed restaurants', S, 2026)] - V[('London', 'Licensed restaurants', S, 2010)]

# ---------- 2. spending (ONS Family Spending / LCF) ----------
nat = rd('spend_national.csv')
for r in nat:
    for k in ('gbp_week', 'total_spend', 'share_of_spend', 'share_recording'):
        r[k] = float(r[k])
    r['fye'] = int(r['fye'])
    r['label'] = f"{r['fye'] - 1}/{str(r['fye'])[2:]}"
    r['pandemic'] = 'Pandemic year' if r['fye'] in (2021, 2022) else 'Normal year'
write('spend_national.csv', nat)
N = {(r['fye'], r['code']): r for r in nat}
ratio = []
for fye in range(2019, 2026):
    d, ph, rm = N[(fye, '11.1.2')], N[(fye, '9.6.2')], N[(fye, '11.1.1')]
    ratio.append(dict(fye=fye, survey_year=d['survey_year'], label=d['label'], drinks_out=d['gbp_week'],
                      package_abroad=ph['gbp_week'], restaurant_meals=rm['gbp_week'], total_spend=d['total_spend'],
                      holiday_per_drinks_pound=round(ph['gbp_week'] / d['gbp_week'], 2),
                      drinks_share=d['share_of_spend'], package_share=ph['share_of_spend'], restaurant_share=rm['share_of_spend'],
                      drinks_recording=d['share_recording'], package_recording=ph['share_recording'],
                      restaurant_recording=rm['share_recording'],
                      pandemic='Pandemic year' if fye in (2021, 2022) else 'Normal year'))
write('spend_ratio.csv', ratio)
R = {r['fye']: r for r in ratio}
H['spend'] = dict(
    drinks_2019=R[2019]['drinks_out'], drinks_2025=R[2025]['drinks_out'], pkg_2019=R[2019]['package_abroad'],
    pkg_2025=R[2025]['package_abroad'], rest_2019=R[2019]['restaurant_meals'], rest_2025=R[2025]['restaurant_meals'],
    total_2019=R[2019]['total_spend'], total_2025=R[2025]['total_spend'],
    ratio_2019=R[2019]['holiday_per_drinks_pound'], ratio_2025=R[2025]['holiday_per_drinks_pound'],
    drinks_share_2019=R[2019]['drinks_share'], drinks_share_2025=R[2025]['drinks_share'],
    pkg_share_2019=R[2019]['package_share'], pkg_share_2025=R[2025]['package_share'],
    rest_share_2019=R[2019]['restaurant_share'], rest_share_2025=R[2025]['restaurant_share'],
    drinks_rec_2019=R[2019]['drinks_recording'], drinks_rec_2025=R[2025]['drinks_recording'],
    rest_rec_2019=R[2019]['restaurant_recording'], rest_rec_2025=R[2025]['restaurant_recording'],
    pkg_rec_2019=R[2019]['package_recording'], pkg_rec_2025=R[2025]['package_recording'],
    drinks_share_change=round(R[2025]['drinks_share'] / R[2019]['drinks_share'] - 1, 4),
    rest_share_change=round(R[2025]['restaurant_share'] / R[2019]['restaurant_share'] - 1, 4),
    pkg_share_change=round(R[2025]['package_share'] / R[2019]['package_share'] - 1, 4),
    total_change=round(R[2025]['total_spend'] / R[2019]['total_spend'] - 1, 4),
    drinks_gbp_change=round(R[2025]['drinks_out'] / R[2019]['drinks_out'] - 1, 4),
    pkg_gbp_change=round(R[2025]['package_abroad'] / R[2019]['package_abroad'] - 1, 4))

age = rd('spend_by_age.csv')
for r in age:
    r['fye'] = int(r['fye']); r['age_order'] = int(r['age_order'])
    r['gbp_week'] = float(r['gbp_week']) if r['gbp_week'] else ''
    r['share_of_spend'] = float(r['share_of_spend']) if r['share_of_spend'] else ''
    r['label'] = f"{r['fye'] - 1}/{str(r['fye'])[2:]}"
write('spend_by_age.csv', age)
A = {(r['fye'], r['code'], r['age_group']): r for r in age}
ages = ['Under 30', '30 to 49', '50 to 64', '65 to 74', '75 and over']
for fye in (2019, 2020):
    H[f'age_{fye}'] = {a: dict(drinks=A[(fye, '11.1.2', a)]['gbp_week'], pkg=A[(fye, '9.6.2', a)]['gbp_week'],
                               rest=A[(fye, '11.1.1', a)]['gbp_week'],
                               drinks_share=A[(fye, '11.1.2', a)]['share_of_spend'], pkg_share=A[(fye, '9.6.2', a)]['share_of_spend'],
                               pkg_per_drinks=round(A[(fye, '9.6.2', a)]['gbp_week'] / A[(fye, '11.1.2', a)]['gbp_week'], 2))
                       for a in ages}

# ---------- 3. travel (ONS Travelpac + Travel trends 2024; ONS mid-year population) ----------
pop = collections.defaultdict(dict)
for r in csv.DictReader(open(os.path.join(P, 'raw', 'nomis_pop.csv'), encoding='utf-8')):
    pop[int(r['DATE_NAME'])][r['C_AGE_NAME']] = int(r['OBS_VALUE'])
# Travel trends 2024 Table 12 covers Great Britain residents only, so 2024 rates use the GB population
pop[2024] = {r['C_AGE_NAME']: int(r['OBS_VALUE']) for r in csv.DictReader(open(os.path.join(P, 'raw', 'nomis_pop_gb2024.csv'), encoding='utf-8'))}
PMAP = {'16-24': ['Aged 16 to 24'], '25-34': ['Aged 25-29', 'Aged 30-34'], '35-44': ['Aged 35-39', 'Aged 40-44'],
        '45-54': ['Aged 45-49', 'Aged 50-54'], '55-64': ['Aged 55-59', 'Aged 60-64'], '65 & over': ['Aged 65+']}
vis, src = collections.defaultdict(float), {}
dk, tot = collections.defaultdict(float), collections.defaultdict(float)
for r in rd('visits_by_age.csv'):
    y = int(r['year'])
    tot[y] += float(r['visits'])
    if r['age_group'] == 'D/K':
        dk[y] += float(r['visits'])
    if r['age_group'] in PMAP:
        vis[(y, r['age_group'])] += float(r['visits']); src[y] = r['source']
trav = []
for (y, a), v in sorted(vis.items()):
    pp = sum(pop[y][k] for k in PMAP[a])
    trav.append(dict(year=y, age_group=a, visits=round(v), population=pp, visits_per_person=round(v / pp, 3), source=src[y],
                     unknown_age_share=round(dk[y] / tot[y], 4)))
write('travel_by_age.csv', trav)
T = {(r['year'], r['age_group']): r for r in trav}
H['travel_vpp'] = {a: {str(y): T[(y, a)]['visits_per_person'] for y in (2009, 2019, 2023, 2024)} for a in PMAP}
H['travel_visits'] = {a: {str(y): T[(y, a)]['visits'] for y in (2009, 2019, 2023, 2024)} for a in PMAP}
H['travel_unknown_age'] = {str(y): round(dk[y] / tot[y], 4) for y in sorted(tot)}
for a, k in (('16-24', 'y1624'), ('25-34', 'y2534')):
    H[f'{k}_vpp_chg_2009_2019'] = round(T[(2019, a)]['visits_per_person'] / T[(2009, a)]['visits_per_person'] - 1, 4)
    H[f'{k}_vpp_chg_2009_2024'] = round(T[(2024, a)]['visits_per_person'] / T[(2009, a)]['visits_per_person'] - 1, 4)

# ---------- 4. FHRS name proxy (snapshot) ----------
fh = rd('fhrs_name_counts.csv')
for r in fh:
    r['premises'] = int(r['premises'])
write('fhrs_name_counts.csv', fh, folders=(SITE,))
F = {(r['term'], r['business_type']): r['premises'] for r in fh}
H['fhrs'] = dict(all=F[('all premises', 'all')], shisha=F[('shisha', 'all')],
                 shisha_food=F.get(('shisha', 'Restaurant/Cafe/Canteen'), 0) + F.get(('shisha', 'Other catering premises'), 0),
                 lounge=F[('lounge', 'all')], lounge_rest=F.get(('lounge', 'Restaurant/Cafe/Canteen'), 0),
                 lounge_pub=F.get(('lounge', 'Pub/bar/nightclub'), 0), nightclub=F[('nightclub', 'all')],
                 pubbarclub=F[('registered as Pub/bar/nightclub', 'Pub/bar/nightclub')], extracted='2026-11-23')

for d in (SITE, TAB):
    json.dump(H, open(os.path.join(d, 'headline.json'), 'w'), indent=1)
print(json.dumps(H, indent=1))
