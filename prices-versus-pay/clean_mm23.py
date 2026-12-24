"""Step 1: pull the CPI / CPIH series this project uses out of the ONS MM23 file (all consumer price series).
Usage: python clean_mm23.py <raw/mm23.csv> <out_dir>
Writes: cpi_monthly_long.csv (series, month, index), series_meta.csv"""
import sys, os, re
import pandas as pd

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = pd.read_csv(src, header=None, low_memory=False)
title, cdid = d.iloc[0], d.iloc[1]
rows = d[d[0].astype(str).str.match(r'^\d{4} [A-Z]{3}$')].copy()
rows['month'] = pd.to_datetime(rows[0].str.title(), format='%Y %b')
rows = rows[rows.month >= '2019-01-01']

meta = []
for i, t in title.items():
    if not isinstance(t, str):
        continue
    m = re.match(r'^(CPIH?) INDEX:?\s*([0-9][0-9.A-Z/]*)?\s*:?\s*(.*?)\s*2015=100$', t)
    if not m:
        continue
    meta.append(dict(cdid=cdid[i], measure=m.group(1), coicop=(m.group(2) or '').strip(), label=m.group(3).strip(' :'), col=i, title=t))
meta = pd.DataFrame(meta)
long = []
for r in meta.itertuples():
    s = pd.to_numeric(rows[r.col], errors='coerce')
    long.append(pd.DataFrame({'cdid': r.cdid, 'month': rows.month.dt.strftime('%Y-%m'), 'index': s.values}).dropna())
long = pd.concat(long)
long.to_csv(os.path.join(out, 'cpi_monthly_long.csv'), index=False)
meta.drop(columns='col').to_csv(os.path.join(out, 'series_meta.csv'), index=False)
print('series', len(meta), 'rows', len(long), 'months', long.month.min(), long.month.max())
