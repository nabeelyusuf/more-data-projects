"""Step 1c. ONS travel data -> visits abroad by UK residents, by age group and year.
  python clean_travel.py <raw/travel folder> <work folder>
2009-2019 and 2021-2023: Travelpac (simplified International Passenger Survey records, weighted visits).
2024: Travel trends 2024, Table 12 (new methods: Great Britain Travel Survey for GB residents). A break in series."""
import csv, glob, os, sys, zipfile, collections
import openpyxl

RAW, WORK = sys.argv[1], sys.argv[2]
AGES = ['0-15', '16-24', '25-34', '35-44', '45-54', '55-64', '65 & over']
agg = collections.defaultdict(float)        # (year, age, purpose_group) -> visits
samples = collections.defaultdict(int)
nulls = collections.defaultdict(int)


def norm_age(a):
    a = str(a).strip().replace(' or over', ' & over').replace('65+', '65 & over')
    return a


def add(row):
    if str(row['ukos']).strip() != 'UK residents':
        return
    y = int(row['Year']); age = norm_age(row['Age']); p = 'Holiday' if str(row['purpose']).strip() == 'Holiday' else 'Other purposes'
    try:
        v = float(row['visits'] or 0)
    except ValueError:          # '#NULL!' cells in the 2021 file: no weighted visits recorded
        nulls[y] += 1; return
    agg[(y, age, p)] += v
    try:
        samples[(y, age)] += int(float(row['sample'] or 0))
    except ValueError:
        pass


for z in sorted(glob.glob(os.path.join(RAW, 'tp_*.zip'))):
    d = z[:-4]
    if not os.path.isdir(d):
        with zipfile.ZipFile(z) as zz:
            zz.extractall(d)
    files = [f for f in glob.glob(os.path.join(d, '**', '*'), recursive=True) if f.lower().endswith(('.xlsx', '.csv')) and 'numeric' not in os.path.basename(f).lower()]
    for f in files:
        if f.lower().endswith('.csv'):
            for row in csv.DictReader(open(f, encoding='utf-8-sig', errors='replace')):
                if 'ukos' in row:
                    add(row)
        else:
            wb = openpyxl.load_workbook(f, read_only=True)
            for ws in wb.worksheets:
                if not ws.title.lower().startswith('labelled'):
                    continue
                it = ws.iter_rows(values_only=True)
                head = [str(h).strip() if h is not None else '' for h in next(it)]
                for r in it:
                    if r[0] is None:
                        continue
                    add(dict(zip(head, r)))
    print(z, 'done; years so far', sorted({k[0] for k in agg}))

rows = []
for (y, age, p), v in sorted(agg.items()):
    rows.append(dict(year=y, age_group=age, purpose=p, visits=round(v), source='Travelpac (IPS)'))

# 2024: Travel trends Table 12 (all purposes only; no purpose split by age)
wb = openpyxl.load_workbook(os.path.join(RAW, 'tt_2024.xlsx'), read_only=True)
t12 = list(wb['12'].iter_rows(values_only=True))
head = t12[10]; tot = next(r for r in t12 if r[0] == 'Total World')
for i, h in enumerate(head):
    if h and 'Visits' in str(h) and 'All Age' not in str(h):
        rows.append(dict(year=2024, age_group=norm_age(str(h).split('\n')[0].strip()), purpose='All purposes', visits=int(tot[i]),
                         source='Travel trends 2024 (new method)'))
allage = next(int(tot[i]) for i, h in enumerate(head) if h and 'All Age' in str(h) and 'Visits' in str(h))
known = sum(r['visits'] for r in rows if r['year'] == 2024)
rows.append(dict(year=2024, age_group='D/K', purpose='All purposes', visits=allage - known,
                 source='Travel trends 2024 (new method): All ages minus the age groups'))
with open(os.path.join(WORK, 'visits_by_age.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(os.path.join(WORK, 'travelpac_samples.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['year', 'age_group', 'interviews']); [w.writerow([*k, v]) for k, v in sorted(samples.items())]
print('visits_by_age.csv', len(rows), 'rows skipped for #NULL! visits:', dict(nulls))
