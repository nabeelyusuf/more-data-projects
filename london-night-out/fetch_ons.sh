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
wb2_2025 familyspendingworkbook2expenditurebyincome/fye2025/workbook2expenditurebyincome.xlsx
wb2_2024 familyspendingworkbook2expenditurebyincome/fye2024/workbook2expenditurebyincome.xlsx
wb2_2023 familyspendingworkbook2expenditurebyincome/fye2023/workbook2expenditurebyincome.xlsx
wb2_2022 familyspendingworkbook2expenditurebyincome/fye2022/workbook2expenditurebyincome.xlsx
wb2_2021 familyspendingworkbook2expenditurebyincome/fye2021/workbook2expenditurebyincome.xlsx
wb2_2020 familyspendingworkbook2expenditurebyincome/fye2020/familyspendingworkbook2expenditurebyincome.xlsx
wb2_2019 familyspendingworkbook2expenditurebyincome/fye2001tofye2019/familyspendingworkbook2expenditurebyincome.xlsx
wb3_2025 familyspendingworkbook3expenditurebyregion/fye2025/workbook3expenditurebyregion.xlsx
LIST
echo DONE
