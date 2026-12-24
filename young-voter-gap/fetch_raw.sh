#!/usr/bin/env bash
# Downloads every raw file analyse.py reads into projects/voting/raw/ (run from projects/voting).
# Generic browser user agent; no personal details sent. Parliament files need a Referer or Cloudflare refuses them.
set -e
mkdir -p raw && cd raw
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
HOC="https://researchbriefings.files.parliament.uk/documents"
REF="https://commonslibrary.parliament.uk/"
curl -sL -A "$UA" -e "$REF" -o HoC-GE2024-results-by-constituency.csv "$HOC/CBP-10009/HoC-GE2024-results-by-constituency.csv"
curl -sL -A "$UA" -e "$REF" -o HoC-GE2019-results-by-constituency.csv "$HOC/CBP-8749/HoC-GE2019-results-by-constituency.csv"
curl -sL -A "$UA" -e "$REF" -o general-elections-and-governments.xlsx "$HOC/CBP-7529/general-elections-and-governments.xlsx"
# ONS mid-2024 population by age, July 2024 Westminster constituencies (England and Wales), via Nomis NM_2014_1
curl -sL -A "$UA" -o ons_pcon_age_mid2024.csv "https://www.nomisweb.co.uk/api/v01/dataset/NM_2014_1.data.csv?geography=TYPE172&date=latest&gender=0&c_age=200,202,204,205,207,208,209&measures=20100&select=date_name,geography_code,geography_name,c_age,c_age_name,obs_value"
# Ipsos How Britain Voted: 2024 data file + earlier web tables
curl -sL -A "$UA" -o ipsos_hbv_2024.xlsx "https://www.ipsos.com/sites/default/files/ct/news/documents/2024-07/how-britain-voted-in-2024-ipsos-data.xlsx"
for s in how-britain-voted-2019-election how-britain-voted-2017-election how-britain-voted-2015 how-britain-voted-2010 how-britain-voted-2005 how-britain-voted-2001 how-britain-voted-1997; do
  curl -sL -A "$UA" -o "ipsos_$s.html" "https://www.ipsos.com/en-uk/$s"
done
# ONS Open Geography: July 2024 constituency centroids and ultra-generalised boundaries (England and Wales)
B="https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Westminster_Parliamentary_Constituencies_July_2024_Boundaries_UK_BUC/FeatureServer/0/query"
curl -sL -A "$UA" -o pcon24_centroids.json "$B?where=1%3D1&outFields=PCON24CD,PCON24NM,LAT,LONG&returnGeometry=false&f=json&resultRecordCount=2000"
curl -sL -A "$UA" -o pcon24_buc.geojson "$B?where=PCON24CD+LIKE+%27E%25%27+OR+PCON24CD+LIKE+%27W%25%27&outFields=PCON24CD&returnGeometry=true&outSR=4326&geometryPrecision=3&maxAllowableOffset=0.004&f=geojson&resultRecordCount=2000"
echo done
