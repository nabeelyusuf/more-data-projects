#!/bin/bash
# Polite downloader for ONS Travel Trends / Travelpac files (run after fetch_ons.sh; ONS rate-limits bursts).
OUT=raw/travel
mkdir -p $OUT
UA="Mozilla/5.0 (portfolio data analysis)"
B=https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/leisureandtourism/datasets
while read name path; do
  [ -z "$name" ] && continue
  f=$OUT/$name
  for try in 1 2 3 4 5 6; do
    if [ -s "$f" ] && [ $(stat -c %s "$f") -gt 10000 ]; then break; fi
    curl -s -L -A "$UA" "$B/$path" -o "$f"
    sz=$(stat -c %s "$f"); echo "$name try$try $sz"
    if [ $sz -gt 10000 ]; then break; fi
    sleep 90
  done
  sleep 25
done <<LIST
tt_2024.xlsx ukresidentsvisitsabroad/2024/ukresidents2024annual.xlsx
tt_2019to2023.xlsx ukresidentsvisitsabroad/2019to2023/traveltrendssection3ukresidentsvisitsabroad.xlsx
tp_2023.zip travelpac/2023/travelpac2023v1.zip
tp_2022.zip travelpac/2022/travelpac2022.zip
tp_2021.zip travelpac/2021/travelpac2021.zip
tp_2009to2019.zip travelpac/2009to2019/travelpac.zip
LIST
echo DONE
