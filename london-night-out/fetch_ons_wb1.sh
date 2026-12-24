#!/bin/bash
# Polite downloader for ONS Family Spending workbooks (ONS rate-limits bursts with Cloudflare error 1015).
OUT=raw/ons
UA="Mozilla/5.0 (portfolio data analysis)"
B=https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/personalandhouseholdfinances/expenditure/datasets
while read name path; do
  [ -z "$name" ] && continue
  f=$OUT/$name.xlsx
  for try in 1 2 3 4 5 6; do
    if [ -s "$f" ] && [ $(stat -c %s "$f") -gt 10000 ]; then break; fi
    curl -s -L -A "$UA" "$B/$path" -o "$f"
    sz=$(stat -c %s "$f"); echo "$name try$try $sz"
    if [ $sz -gt 10000 ]; then break; fi
    sleep 90
  done
  sleep 25
done <<LIST
wb1_2022 familyspendingworkbook1detailedexpenditureandtrends/fye2022/workbook1detailedexpenditureandtrends.xlsx
wb1_2021 familyspendingworkbook1detailedexpenditureandtrends/fye2021/workbook1detailedexpenditureandtrends1.xlsx
wb1_2020 familyspendingworkbook1detailedexpenditureandtrends/fye2020/familyspendingworkbook1detailedexpenditureandtrends.xlsx
wb1_2019 familyspendingworkbook1detailedexpenditureandtrends/fye2001tofye2019/familyspendingworkbook1detailedexpenditureandtrends.xlsx
LIST
echo DONE
