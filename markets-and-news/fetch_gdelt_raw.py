"""Fallback news timing from GDELT 2.0 raw 15-minute event exports (data.gdeltproject.org; no key).
For each 15-minute file in a window, counts the distinct source articles whose event involves Iran (actor country IRN
or action geo Iran) and all distinct source articles, then writes a DOC-API-shaped JSON (value = Iran articles, norm = all).
Usage: python fetch_gdelt_raw.py <out_dir> <name> <start YYYYmmddHHMM> <end YYYYmmddHHMM>"""
import sys, os, io, csv, json, time, zipfile, urllib.request
from datetime import datetime, timedelta

OUT, NAME, S, E = sys.argv[1:5]
UA = 'Mozilla/5.0 (compatible; research-script)'
t, end = datetime.strptime(S, '%Y%m%d%H%M'), datetime.strptime(E, '%Y%m%d%H%M')
rows = []
csv.field_size_limit(10**7)
while t <= end:
    stamp = t.strftime('%Y%m%d%H%M%S')
    url = f'http://data.gdeltproject.org/gdeltv2/{stamp}.export.CSV.zip'
    for attempt in range(3):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60).read()
            z = zipfile.ZipFile(io.BytesIO(raw))
            txt = z.read(z.namelist()[0]).decode('utf-8', 'replace')
            iran, allu = set(), set()
            for f in csv.reader(io.StringIO(txt), delimiter='\t'):
                if len(f) < 61:
                    continue
                u = f[60]
                allu.add(u)
                if f[7] == 'IRN' or f[17] == 'IRN' or f[53] == 'IR' or f[37] == 'IR' or f[45] == 'IR':
                    iran.add(u)
            rows.append(dict(date=t.strftime('%Y%m%dT%H%M%SZ'), value=len(iran), norm=len(allu)))
            break
        except Exception as ex:
            if '404' in repr(ex):
                break
            time.sleep(3)
    t += timedelta(minutes=15)
    time.sleep(0.3)
json.dump({'source': 'gdelt v2 raw event exports', 'timeline': [{'series': 'Iran articles', 'data': rows}]},
          open(os.path.join(OUT, NAME + '.json'), 'w'))
print(NAME, len(rows))
