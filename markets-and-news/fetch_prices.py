"""Download daily (2023-06 onward) and 60-minute bars (last ~729 days) from Yahoo via yfinance.
Usage: python fetch_prices.py <raw_dir>"""
import sys, os, time
import yfinance as yf

RAW = sys.argv[1]
TICKERS = ['BZ=F', 'CL=F', 'GC=F', '^GSPC', 'SPY', '^VIX', 'LMT', 'NOC', 'RTX', 'GD', 'BA.L', '^FTSE',
           'DAL', 'UAL', 'IAG.L', 'FRO', 'XOM', 'BP.L', 'SHEL.L', 'ITA', 'JETS', 'USO']
os.makedirs(os.path.join(RAW, 'daily'), exist_ok=True)
os.makedirs(os.path.join(RAW, 'hourly'), exist_ok=True)
for t in TICKERS:
    safe = t.replace('^', 'IDX_').replace('=', '_').replace('.', '_')
    for kind, kw in [('daily', dict(start='2023-06-01', end='2026-11-21', interval='1d')),
                     ('hourly', dict(period='729d', interval='60m'))]:
        for attempt in range(3):
            try:
                df = yf.download(t, auto_adjust=False, progress=False, multi_level_index=False, **kw)
                if len(df):
                    df.to_csv(os.path.join(RAW, kind, safe + '.csv'))
                    print(kind, t, len(df), df.index.min(), df.index.max(), flush=True)
                    break
                print(kind, t, 'EMPTY', flush=True)
            except Exception as e:
                print(kind, t, 'ERR', repr(e)[:200], flush=True)
            time.sleep(3)
        time.sleep(1)
