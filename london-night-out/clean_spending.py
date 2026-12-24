"""Step 1b. ONS Family Spending (Living Costs and Food Survey) -> tidy CSVs.
  python clean_spending.py <raw/ons folder> <work folder>
Reads Table A1 (all households, FYE2019-FYE2025) and Table A11 (by age of household reference person,
FYE2019-FYE2022, the last edition that published it). Values are average weekly household spend in GBP.
'Recording households' in A1 = unweighted number of diary households that recorded any spend on the item."""
import csv, os, sys
import openpyxl

RAW, WORK = sys.argv[1], sys.argv[2]
ITEMS = {'11.1.2': 'Drinks out (alcohol away from home)', '11.1.1': 'Restaurant and cafe meals',
         '9.6.2': 'Package holidays abroad', '11.2.2': 'Holiday accommodation abroad', '11.1.3': 'Takeaways eaten at home',
         '2.1': 'Alcohol bought to drink at home'}
AGES = ['Under 30', '30 to 49', '50 to 64', '65 to 74', '75 and over', 'All households']


def num(v):
    """ONS marks: '..' suppressed, '[x]' = fewer than 20 recording households (unreliable). Returns (value, flag)."""
    if v is None:
        return None, 'missing'
    s = str(v).strip().replace(',', '')
    if s in ('..', '', '-'):
        return None, 'suppressed'
    if s.startswith('['):
        return float(s.strip('[]')), 'low sample'
    return float(s), ''


def code_of(r):
    for c in r[:3]:
        if c is not None and str(c).strip() in ITEMS:
            return str(c).strip()
    return None


nat, age = [], []
for fye in range(2019, 2026):
    wb = openpyxl.load_workbook(os.path.join(RAW, f'wb1_{fye}.xlsx'), read_only=True, data_only=True)
    ws = wb['A1']
    hh_sample = total = None
    found = {}
    for r in ws.iter_rows(values_only=True):
        if r[0] and str(r[0]).strip() == 'Total number of households':
            hh_sample = num(r[8])[0]
        if r[0] and str(r[0]).strip() == 'Total expenditure':
            total = num(r[6])[0]
        c = code_of(r)
        if c and c not in found:
            # 2.1 sits in col 0, sub-items in col 1; the value is always column 6, recording households column 8
            found[c] = (num(r[6])[0], num(r[8])[0])
    assert total and hh_sample and len(found) == len(ITEMS), (fye, found.keys())
    for c, (v, rec) in found.items():
        nat.append(dict(fye=fye, survey_year=f'Apr {fye-1} - Mar {fye}', code=c, item=ITEMS[c], gbp_week=v,
                        total_spend=total, share_of_spend=round(v / total, 5), recording_households=int(rec),
                        sample_households=int(hh_sample), share_recording=round(rec / hh_sample, 4)))
    if fye <= 2022:
        ws = wb['A11']
        rows = list(ws.iter_rows(values_only=True))
        tot = next(r for r in rows if r[0] and str(r[0]).strip() == 'Total expenditure')
        done = set()
        for r in rows:
            c = code_of(r)
            if c and c not in done:
                done.add(c)
                for k, a in enumerate(AGES):
                    v, flag = num(r[4 + k]); t = num(tot[4 + k])[0]
                    age.append(dict(fye=fye, code=c, item=ITEMS[c], age_group=a, age_order=k + 1, gbp_week=v, flag=flag,
                                    total_spend=t, share_of_spend=round(v / t, 5) if v is not None else None))
        assert len(done) == len(ITEMS), (fye, done)

for name, rows in (('spend_national.csv', nat), ('spend_by_age.csv', age)):
    with open(os.path.join(WORK, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(name, len(rows))
