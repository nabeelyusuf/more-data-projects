"""Step 1a. ONS UK Business Counts (Nomis, IDBR) and the FSA Food Hygiene Rating register -> tidy CSVs.
  python clean_business.py <raw folder> <work folder>
Nomis NM_141_1 = local units (sites), NM_142_1 = enterprises (businesses); live in March of each year; rounded to 5.
SIC 2007: 56.30/1 Licensed clubs (nightclubs and social clubs), 56.30/2 Public houses and bars (incl. cocktail lounges,
discotheques where drink sales predominate), 56.10/1 Licensed restaurants, 56.10/2 Unlicensed restaurants and cafes."""
import csv, glob, os, re, sys
import xml.etree.ElementTree as ET

RAW, WORK = sys.argv[1], sys.argv[2]
LABEL = {'56301': 'Licensed clubs', '56302': 'Pubs and bars', '56101': 'Licensed restaurants', '56102': 'Cafes and unlicensed restaurants'}
rows = []
for ds, unit in (('141', 'Sites (local units)'), ('142', 'Businesses (enterprises)')):
    for r in csv.DictReader(open(os.path.join(RAW, f'nomis_{ds}.csv'), encoding='utf-8')):
        code = r['INDUSTRY_NAME'][:5]
        rows.append(dict(year=int(r['DATE_NAME']), area=r['GEOGRAPHY_NAME'], area_code=r['GEOGRAPHY_CODE'], sic=code,
                         venue_type=LABEL[code], unit=unit, count=int(r['OBS_VALUE'])))
base = {(r['area'], r['venue_type'], r['unit']): r['count'] for r in rows if r['year'] == 2010}
for r in rows:
    r['index_2010'] = round(100 * r['count'] / base[(r['area'], r['venue_type'], r['unit'])], 1)
rows.sort(key=lambda r: (r['unit'], r['area'], r['venue_type'], r['year']))
with open(os.path.join(WORK, 'venues.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('venues.csv', len(rows))

# FHRS: London register snapshot. Count names, not a history.
PAT = {'shisha': r'shisha|sheesha|shesha|hookah|hooka\b|nargil', 'lounge': r'\blounge', 'nightclub': r'night ?club|nite ?club|discoth'}
fh = []
for f in sorted(glob.glob(os.path.join(RAW, 'fhrs', 'FHRS5*.xml'))):
    for e in ET.parse(f).getroot().iter('EstablishmentDetail'):
        fh.append(((e.findtext('BusinessName') or ''), (e.findtext('BusinessType') or ''), (e.findtext('LocalAuthorityName') or '')))
out = [dict(term='all premises', business_type='all', premises=len(fh))]
for term, p in PAT.items():
    hits = [x for x in fh if re.search(p, x[0], re.I)]
    out.append(dict(term=term, business_type='all', premises=len(hits)))
    for bt in sorted({x[1] for x in hits}):
        out.append(dict(term=term, business_type=bt, premises=sum(x[1] == bt for x in hits)))
out.append(dict(term='registered as Pub/bar/nightclub', business_type='Pub/bar/nightclub', premises=sum(x[1] == 'Pub/bar/nightclub' for x in fh)))
with open(os.path.join(WORK, 'fhrs_name_counts.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['term', 'business_type', 'premises']); w.writeheader(); w.writerows(out)
print('fhrs_name_counts.csv'); [print(' ', o) for o in out]
