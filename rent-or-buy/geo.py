"""Step 3: council outlines for the page's map (England and Wales), as small SVG paths.

Usage: python geo.py <raw/lad23_buc.geojson> <site/rentbuy/data/map.json> <tableau_data_dir>
Source: ONS Open Geography, Local Authority Districts (December 2023) Boundaries UK BUC (OGL v3).
Also writes a centroid CSV (lat/long published by ONS) for the Tableau map.
"""
import json
import math
import sys
from pathlib import Path

src, out, tab = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
g = json.loads(src.read_text())
KEEP = ("E06", "E07", "E08", "E09", "W06")
feats = [f for f in g["features"] if f["properties"]["LAD23CD"][:3] in KEEP]
# Barnsley and Sheffield took new codes in April 2024; PIPR and UK HPI use the new ones
RECODE = {"E08000016": "E08000038", "E08000019": "E08000039"}
for f in feats:
    f["properties"]["LAD23CD"] = RECODE.get(f["properties"]["LAD23CD"], f["properties"]["LAD23CD"])
LAT0 = math.radians(52.5)
W = 600.0


def proj(lon, lat):
    return lon * math.cos(LAT0), -lat

xs, ys = [], []
for f in feats:
    geom = f["geometry"]
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        for ring in poly:
            for lon, lat in ring:
                x, y = proj(lon, lat)
                xs.append(x)
                ys.append(y)
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
s = W / (x1 - x0)
H = (y1 - y0) * s

paths = {}
for f in feats:
    geom = f["geometry"]
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    parts = []
    for poly in polys:
        for ring in poly:
            pts, last = [], None
            for lon, lat in ring:
                x, y = proj(lon, lat)
                p = (round((x - x0) * s, 1), round((y - y0) * s, 1))
                if p != last:
                    pts.append(p)
                    last = p
            if len(pts) >= 3:
                parts.append("M" + "L".join(f"{a:g},{b:g}" for a, b in pts) + "Z")
    paths[f["properties"]["LAD23CD"]] = "".join(parts)

out.write_text(json.dumps({"w": W, "h": round(H, 1), "paths": paths}, separators=(",", ":")))
print("councils", len(paths), "size KB", out.stat().st_size // 1024, "viewBox", W, round(H, 1))

with open(tab / "rentbuy_places.csv", "w", encoding="utf-8") as fh:
    fh.write("code,lat,lon\n")
    for f in feats:
        p = f["properties"]
        fh.write(f'{p["LAD23CD"]},{p["LAT"]},{p["LONG"]}\n')
