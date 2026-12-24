"""Fetch GDELT DOC 2.0 article-volume timelines around each event (no key, generic UA, polite pacing).
Usage: python fetch_gdelt.py <out_dir> [name ...]"""
import sys, os, time, json, urllib.request, urllib.parse

OUT = sys.argv[1]
ONLY = set(sys.argv[2:])
UA = 'Mozilla/5.0 (compatible; research-script)'
Q = 'iran (strike OR strikes OR missile OR missiles OR attack OR ceasefire OR hormuz)'
# name: (start, end) UTC windows; short windows give 15-minute resolution
WIN = {
    'apr2024': ('20240412000000', '20240416000000'),
    'oct2024': ('20240930000000', '20241003000000'),
    'jun2025a': ('20250611120000', '20250614120000'),
    'jun2025b': ('20250620120000', '20250623120000'),
    'jun2025c': ('20250622120000', '20250625120000'),
    'feb2026': ('20260226120000', '20260302120000'),
    'apr2026': ('20260406000000', '20260409000000'),
    'jul2026': ('20260705000000', '20260709000000'),
    'sep2026': ('20260830000000', '20260902120000'),
    'baseline_2025': ('20250101000000', '20251231000000'),
    'baseline_2026': ('20260101000000', '20261120000000'),
    'baseline_2024': ('20240101000000', '20241231000000'),
}


def get(url):
    for attempt in range(8):
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        try:
            body = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
        except Exception as e:
            body = 'ERR ' + repr(e)
        if body.lstrip().startswith('{') and '"timeline"' in body:
            return body
        print('  retry', attempt, body[:80].replace('\n', ' '), flush=True)
        time.sleep(300)
    return None


time.sleep(240)
for name, (s, e) in WIN.items():
    if name.startswith('baseline'):
        continue
    if ONLY and name not in ONLY:
        continue
    path = os.path.join(OUT, name + '.json')
    if os.path.exists(path):
        continue
    url = 'https://api.gdeltproject.org/api/v2/doc/doc?' + urllib.parse.urlencode(
        dict(query=Q, mode='timelinevolraw', format='json', startdatetime=s, enddatetime=e))
    body = get(url)
    if body:
        open(path, 'w', encoding='utf-8').write(body)
        d = json.loads(body)
        t = d.get('timeline', [{}])[0].get('data', [])
        print(name, len(t), t[0]['date'] if t else None, t[1]['date'] if len(t) > 1 else None, flush=True)
    else:
        print(name, 'FAILED', flush=True)
    time.sleep(75)
