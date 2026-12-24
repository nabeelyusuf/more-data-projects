"""Step 2: everyday prices vs pay since January 2021, and who felt it most.
Usage: python analyse.py <raw_dir> <work_dir> <site_data_dir>
Reads: work/cpi_monthly_long.csv + work/series_meta.csv (from clean_mm23.py), raw/earn01nov2026.xls,
       raw/hci_aprjun2026.xlsx, raw/upload-pricequotes202101.csv, raw/upload-pricequotes202609.csv
Writes the small CSV/JSON files the page, the Tableau workbook and the Power BI report use."""
import sys, os, json, re
import warnings
import pandas as pd
import numpy as np

warnings.filterwarnings('ignore')
RAW, WORK, SITE = sys.argv[1:4]
for d in (SITE,):
    os.makedirs(d, exist_ok=True)
START, END, HCI_END = '2021-01', '2026-09', '2026-06'   # END = latest month with both prices and pay

# ------------------------------------------------------------------ prices (CPI / CPIH)
L = pd.read_csv(os.path.join(WORK, 'cpi_monthly_long.csv'))
META = pd.read_csv(os.path.join(WORK, 'series_meta.csv')).set_index('cdid')
W = L.pivot(index='cdid', columns='month', values='index')
months = [m for m in W.columns if START <= m <= END]
cpi_latest = L.month.max()

# ------------------------------------------------------------------ pay (AWE, EARN01, seasonally adjusted, GB)
def awe_sheet(name):
    d = pd.read_excel(os.path.join(RAW, 'earn01nov2026.xls'), sheet_name=name, header=None)
    codes = d.iloc[7]
    body = d[pd.to_datetime(d[0], errors='coerce').notna()].copy()
    body.index = pd.to_datetime(body[0]).dt.strftime('%Y-%m')
    return body, codes

tp, codes = awe_sheet('3. AWE Regular Pay')   # regular pay: excludes bonuses and arrears, so single months are not distorted
col = {c: i for i, c in codes.items() if isinstance(c, str)}
SECTORS = {'KAI7': 'Whole economy', 'KAJ2': 'Private sector', 'KAJ5': 'Public sector',
           'K5E2': 'Retail, wholesale, hotels & restaurants', 'K5DU': 'Manufacturing', 'K5DX': 'Construction',
           'K5DO': 'Finance & business services'}
pay = pd.DataFrame({name: pd.to_numeric(tp[col[c]], errors='coerce') for c, name in SECTORS.items()})
pay_latest = pay['Whole economy'].dropna().index.max()
assert pay_latest >= END, pay_latest
real_sheet, rcodes = awe_sheet('6. Real AWE')
rcol = {c: i for i, c in rcodes.items() if isinstance(c, str)}
ons_real = pd.to_numeric(real_sheet[rcol['A2F8']], errors='coerce')     # ONS real AWE index (regular pay, 2015=100)

cpih, cpi = W.loc['L522'], W.loc['D7BT']
awe = pay['Whole economy']
g = lambda s, a=START, b=END: s[b] / s[a] - 1
pay_g, cpih_g, cpi_g = g(awe), g(cpih), g(cpi)

# real pay: ONS's own real AWE (regular pay deflated by CPIH, then seasonally adjusted), Jan 2021 = 100.
# My own AWE / CPIH ratio is kept as a check; it differs a little because ONS seasonally adjusts the real series.
real_idx = (ons_real.loc[START:END] / ons_real[START] * 100)
own = (awe / cpih.reindex(awe.index)).loc[START:END]
own_idx = own / own[START] * 100
max_diff = float((own_idx - real_idx).abs().max())
trough_m = real_idx.idxmin()
back_m = next((m for m in real_idx.index if m > trough_m and real_idx[m] >= 100), None)
# shortfall: in each month below the Jan-2021 line, how much more a week pay needed to buy what it bought then
gap = pd.DataFrame({'month': real_idx.index, 'actual': awe.loc[START:END].values})
gap['needed'] = gap.actual * 100 / real_idx.values
gap['gap'] = gap.needed - gap.actual
months_below = int((gap.gap > 0).sum())
lost_total = float(gap.loc[gap.gap > 0, 'gap'].sum() * 52.1775 / 12)   # weeks per month

# ------------------------------------------------------------------ index lines for the hero chart
LINES = [('Pay', None), ('All prices (CPIH)', 'L522'), ('Food & soft drinks', 'D7BU'), ('Household energy', 'D7CH'),
         ('Rent', 'D7CE'), ('Takeaways', 'L7IC'), ('Petrol & diesel', 'D7EC')]
rows = []
for name, c in LINES:
    s = awe if c is None else W.loc[c]
    for m in months:
        rows.append(dict(month=m, series=name, index=round(float(s[m] / s[START] * 100), 2)))
lines = pd.DataFrame(rows)
lines.to_csv(os.path.join(SITE, 'index_lines.csv'), index=False)

# ------------------------------------------------------------------ everyday items (CPI COICOP 4/5 level)
ITEMS = [  # (cdid, plain name, basket)
    ('L79E', 'Olive oil', 'Food cupboard'), ('L79D', 'Margarine & spreads', 'Food cupboard'), ('L79U', 'Sugar', 'Food cupboard'),
    ('L78N', 'Pasta', 'Food cupboard'), ('L7A3', 'Sauces & spices', 'Food cupboard'), ('L78H', 'Rice', 'Food cupboard'),
    ('L78O', 'Breakfast cereal', 'Food cupboard'), ('L7A6', 'Coffee', 'Food cupboard'), ('L7A8', 'Tea', 'Food cupboard'),
    ('L79X', 'Chocolate', 'Food cupboard'), ('L79R', 'Crisps', 'Food cupboard'),
    ('L78J', 'Bread', 'Fresh & chilled'), ('L793', 'Whole milk', 'Fresh & chilled'), ('L794', 'Semi-skimmed & skimmed milk', 'Fresh & chilled'),
    ('L79C', 'Butter', 'Fresh & chilled'), ('L797', 'Cheese', 'Fresh & chilled'), ('L79A', 'Eggs', 'Fresh & chilled'),
    ('L796', 'Yoghurt', 'Fresh & chilled'), ('L78Q', 'Beef', 'Fresh & chilled'), ('L78R', 'Pork', 'Fresh & chilled'),
    ('L78U', 'Chicken & poultry', 'Fresh & chilled'), ('L78Y', 'Fresh fish', 'Fresh & chilled'), ('L79G', 'Fresh fruit', 'Fresh & chilled'),
    ('L79M', 'Fresh vegetables', 'Fresh & chilled'), ('L79Q', 'Potatoes', 'Fresh & chilled'), ('L79N', 'Frozen vegetables', 'Fresh & chilled'),
    ('L7A4', 'Ready meals', 'Fresh & chilled'), ('L7AE', 'Soft drinks', 'Fresh & chilled'), ('L7AC', 'Bottled water', 'Fresh & chilled'),
    ('D7DU', 'Gas', 'Home'), ('D7DT', 'Electricity', 'Home'), ('D7CE', 'Rent', 'Home'), ('D7DR', 'Water bills', 'Home'),
    ('L7GK', 'Broadband', 'Home'), ('L7F8', 'Cleaning products', 'Home'), ('L7IQ', 'Toiletries', 'Home'),
    ('L7IC', 'Takeaways & fast food', 'Eating out'), ('L7I8', 'Restaurants & cafes', 'Eating out'),
    ('L7FO', 'Diesel', 'Getting about'), ('L7FP', 'Petrol', 'Getting about'), ('L7JE', 'Car insurance', 'Getting about'),
    ('L7FZ', 'Bus & coach fares', 'Getting about'), ('L7FV', 'Train fares', 'Getting about'),
    ('L7J2', 'Childcare', 'Family'), ('L7HG', 'Pet food & products', 'Family'),
]
it = []
for c, name, basket in ITEMS:
    s = W.loc[c]
    yoy = (s / s.shift(12) - 1).loc[START:END]
    it.append(dict(item=name, basket=basket, cdid=c, coicop=META.loc[c, 'coicop'], ons_label=META.loc[c, 'label'],
                   index_jan21=float(s[START]), index_end=float(s[END]), change=round(float(g(s)), 4),
                   peak_yoy=round(float(yoy.max()), 4), peak_month=yoy.idxmax(),
                   vs_pay_pts=round(float(g(s) - pay_g) * 100, 1), faster_than_pay='Yes' if g(s) > pay_g else 'No'))
items = pd.DataFrame(it).sort_values('change', ascending=False)
items['rank'] = range(1, len(items) + 1)
items.to_csv(os.path.join(SITE, 'items.csv'), index=False)

# all CPI COICOP-5 subclasses: how unusual are the everyday risers?
sub = META[(META.measure == 'CPI') & META.coicop.str.count(r'\.').ge(3)].copy()
sub['change'] = [g(W.loc[c]) for c in sub.index]
sub = sub.dropna(subset=['change'])
share_faster = float((sub.change > pay_g).mean())
food_sub = sub[sub.coicop.str.startswith('01.')]
food_faster = int((food_sub.change > pay_g).sum())

# ------------------------------------------------------------------ takeaway shelf prices (price quotes)
qa = pd.read_csv(os.path.join(RAW, 'upload-pricequotes202101.csv'))
qb = pd.read_csv(os.path.join(RAW, 'upload-pricequotes202609.csv'))
qa = qa[(qa.PRICE > 0) & qa.VALIDITY.isin([3, 4])]
qb = qb[(qb.PRICE > 0) & (qb.VALIDITY.astype(str) == 'True')]
TAKE = {220301: 'Fish & chips', 220326: 'Chicken & chips', 220328: 'Burger in a bun', 220323: 'Kebab',
        220319: 'Chinese takeaway', 220318: 'Indian takeaway', 220316: 'Pizza (takeaway or delivered)',
        220327: 'Hot savoury pastry'}
tk = []
for iid, name in TAKE.items():
    a, b = qa[qa.ITEM_ID == iid], qb[qb.CS_ID == iid]
    tk.append(dict(item=name, ons_desc_2021=a.ITEM_DESC.iloc[0].strip(), ons_desc_2026=b.CS_DESC.iloc[0].strip(),
                   avg_price_jan21=round(a.PRICE.mean(), 2), avg_price_sep26=round(b.PRICE.mean(), 2),
                   median_jan21=round(a.PRICE.median(), 2), median_sep26=round(b.PRICE.median(), 2),
                   quotes_jan21=len(a), quotes_sep26=len(b)))
tk = pd.DataFrame(tk)
tk['change'] = (tk.avg_price_sep26 / tk.avg_price_jan21 - 1).round(4)
tk['median_change'] = (tk.median_sep26 / tk.median_jan21 - 1).round(4)
tk['pay_matched_price'] = (tk.avg_price_jan21 * (1 + pay_g)).round(2)
tk = tk.sort_values('change', ascending=False)
tk.to_csv(os.path.join(SITE, 'takeaways.csv'), index=False)

# ------------------------------------------------------------------ who: Household Costs Indices
HX = os.path.join(RAW, 'hci_aprjun2026.xlsx')
def hci_table(sheet, kind):
    d = pd.read_excel(HX, sheet_name=sheet, header=None)
    head = d.iloc[3]
    body = d.iloc[4:].copy()
    body = body[body[0].astype(str).str.match(r'^[A-Z][a-z]{2}-\d{4}')]
    body.index = pd.to_datetime(body[0].astype(str).str[:8], format='%b-%Y').dt.strftime('%Y-%m')
    out = []
    for i, h in head.items():
        if i == 0 or not isinstance(h, str):
            continue
        grp, code, label = [x.strip() for x in h.split('\n')[:3]]
        s = pd.to_numeric(body[i], errors='coerce')
        out.append(dict(kind=kind, group=grp, code=code, label=label, series=s))
    return out
H = hci_table('Table 4', 'Income decile') + hci_table('Table 9', 'Housing') + hci_table('Table 14', 'Retirement') \
    + hci_table('Table 19', 'Children') + hci_table('Table 24', 'All households')
NICE = {'Mortgagor and other owner occupier': 'Mortgage holders', 'Outright owner occupier': 'Own outright',
        'Private renter': 'Private renters', 'Social and other renter': 'Social renters', 'Non-Retired': 'Working-age',
        'Retired': 'Retired', 'With Children': 'With children', 'Without Children': 'No children', 'All Households': 'All households'}
for h in H:
    h['nice'] = NICE.get(h['group'], h['group'].replace('Decile', 'Income decile'))
pay_g_hci = g(awe, START, HCI_END)
grp = []
for h in H:
    s = h['series']
    if h['code'] not in ('0', '01', '04.5', '04.1a', '04.2a'):
        continue
    if pd.isna(s.get(START)) or pd.isna(s.get(HCI_END)):
        continue
    grp.append(dict(kind=h['kind'], group=h['nice'], code=h['code'], label=h['label'],
                    change=round(float(s[HCI_END] / s[START] - 1), 4)))
grp = pd.DataFrame(grp)
allitems = grp[grp.code == '0'].copy()
allitems['real_pay_gap_pts'] = ((allitems.change - pay_g_hci) * 100).round(1)
# 2022 spending weights (the year the squeeze peaked): food + household energy, per 1,000 spent
def weights(sheet, kind):
    d = pd.read_excel(HX, sheet_name=sheet, header=None)
    head = d.iloc[3]
    rowi = d.index[d[0].astype(str).str.strip() == '2022'][0]
    out = {}
    for i, h in head.items():
        if i == 0 or not isinstance(h, str):
            continue
        g_, code, _ = [x.strip() for x in h.split('\n')[:3]]
        out.setdefault(NICE.get(g_, g_.replace('Decile', 'Income decile')), {})[code] = pd.to_numeric(d.iloc[rowi, i], errors='coerce')
    return out
WT = {}
for sh, k in [('Table 5', 'Income decile'), ('Table 10', 'Housing'), ('Table 15', 'Retirement'), ('Table 20', 'Children'), ('Table 25', 'All households')]:
    WT.update(weights(sh, k))
allitems['food_energy_share_2022'] = [round((WT[gname]['01'] + WT[gname]['04.5']) / 1000, 4) for gname in allitems.group]
allitems['food_share_2022'] = [round(WT[gname]['01'] / 1000, 4) for gname in allitems.group]
allitems['energy_share_2022'] = [round(WT[gname]['04.5'] / 1000, 4) for gname in allitems.group]
piv = grp.pivot_table(index='group', columns='code', values='change')
allitems['food_change'] = allitems.group.map(piv['01']).round(4)
allitems['energy_change'] = allitems.group.map(piv['04.5']).round(4)
order = {'All households': 0, 'Income decile': 1, 'Housing': 2, 'Retirement': 3, 'Children': 4}
allitems['kind_order'] = allitems.kind.map(order)
allitems['decile'] = allitems.group.str.extract(r'(\d+)$')[0].fillna(0).astype(int)
allitems = allitems.sort_values(['kind_order', 'decile', 'change']).drop(columns='code')
allitems.to_csv(os.path.join(SITE, 'households.csv'), index=False)

# monthly HCI all-items lines for the groups, Jan 2021 = 100 (plus pay) for Tableau / Power BI
hm = []
for h in H:
    if h['code'] != '0':
        continue
    s = h['series'].loc[START:HCI_END]
    for m, v in s.items():
        hm.append(dict(month=m, kind=h['kind'], group=h['nice'], index=round(float(v / s[START] * 100), 2)))
for m in awe.loc[START:HCI_END].index:
    hm.append(dict(month=m, kind='Pay', group='Pay (AWE)', index=round(float(awe[m] / awe[START] * 100), 2)))
hm = pd.DataFrame(hm)
hm.to_csv(os.path.join(SITE, 'household_months.csv'), index=False)

# ------------------------------------------------------------------ pay by sector vs prices
sec = []
for name in SECTORS.values():
    s = pay[name]
    sec.append(dict(sector=name, pay_jan21=round(float(s[START]), 2), pay_end=round(float(s[END]), 2),
                    pay_change=round(float(g(s)), 4), real_change=round(float((1 + g(s)) / (1 + cpih_g) - 1), 4),
                    needed=round(float(s[START] * (1 + cpih_g)), 2)))
sec = pd.DataFrame(sec).sort_values('real_change')
sec.to_csv(os.path.join(SITE, 'sectors.csv'), index=False)

real_rows = pd.DataFrame({'month': real_idx.index, 'pay': awe.loc[START:END].round(2).values,
                          'cpih': cpih.loc[START:END].values, 'real_index': real_idx.round(2).values,
                          'needed_to_keep_up': gap.needed.round(2).values})
real_rows.to_csv(os.path.join(SITE, 'real_pay.csv'), index=False)

# ------------------------------------------------------------------ headline
food = items[items.basket.isin(['Food cupboard', 'Fresh & chilled'])]
dec = allitems[allitems.kind == 'Income decile'].set_index('group')
ten = allitems[allitems.kind == 'Housing'].set_index('group')
retail = sec.set_index('sector').loc['Retail, wholesale, hotels & restaurants']
K = dict(
    start=START, end=END, hci_end=HCI_END, cpi_latest_month=cpi_latest, pay_latest_month=pay_latest,
    pay_change=round(pay_g, 4), cpih_change=round(cpih_g, 4), cpi_change=round(cpi_g, 4),
    pay_jan21=round(float(awe[START]), 2), pay_end=round(float(awe[END]), 2),
    real_change=round(float(real_idx[END] / 100 - 1), 4), real_trough=round(float(real_idx.min() / 100 - 1), 4), trough_month=trough_m,
    back_month=back_m, months_below=months_below, lost_total=round(lost_total), max_diff_vs_ons_real=round(max_diff, 3),
    items_n=len(items), items_faster=int((items.change > pay_g).sum()),
    food_items_n=len(food), food_items_faster=int((food.change > pay_g).sum()),
    food_index_change=round(float(g(W.loc['D7BU'])), 4), energy_change=round(float(g(W.loc['D7CH'])), 4),
    rent_change=round(float(g(W.loc['D7CE'])), 4), takeaway_change=round(float(g(W.loc['L7IC'])), 4),
    subclasses_n=len(sub), subclasses_faster_share=round(share_faster, 4), food_subclasses_n=len(food_sub), food_subclasses_faster=food_faster,
    top=items.head(5)[['item', 'change']].to_dict('records'),
    pay_change_hci=round(pay_g_hci, 4),
    dec1=round(float(dec.loc['Income decile 1', 'change']), 4), dec10=round(float(dec.loc['Income decile 10', 'change']), 4),
    dec1_fe_share=float(dec.loc['Income decile 1', 'food_energy_share_2022']), dec10_fe_share=float(dec.loc['Income decile 10', 'food_energy_share_2022']),
    hardest=allitems[allitems.kind != 'All households'].sort_values('change').iloc[-1][['group', 'change']].to_dict(),
    softest=allitems[allitems.kind != 'All households'].sort_values('change').iloc[0][['group', 'change']].to_dict(),
    all_hh=round(float(allitems[allitems.kind == 'All households'].change.iloc[0]), 4),
    retail_pay_change=float(retail.pay_change), retail_real=float(retail.real_change),
    retail_pay_jan21=float(retail.pay_jan21), retail_pay_end=float(retail.pay_end), retail_needed=float(retail.needed),
    dec1_peak_yoy=round(float((lambda x: (x / x.shift(12) - 1).max())(next(h['series'] for h in H if h['nice'] == 'Income decile 1' and h['code'] == '0'))), 4),
    dec10_peak_yoy=round(float((lambda x: (x / x.shift(12) - 1).max())(next(h['series'] for h in H if h['nice'] == 'Income decile 10' and h['code'] == '0'))), 4),
    mip_change_all=round(float(piv.loc['All households', '04.2a']), 4),
    mip_change_mortgage=round(float(piv.loc['Mortgage holders', '04.2a']), 4),
    private_rent_change_renters=round(float(piv.loc['Private renters', '04.1a']), 4),
    renters_rent_share_2022=round(float(WT['Private renters']['04.1a']) / 1000, 4),
    all_rent_share_2022=round(float(WT['All households']['04.1a']) / 1000, 4),
    mortgage_mip_share_2022=round(float(WT['Mortgage holders']['04.2a']) / 1000, 4),
    takeaway_top=tk.iloc[0][['item', 'avg_price_jan21', 'avg_price_sep26', 'change', 'pay_matched_price']].to_dict(),
)
json.dump(K, open(os.path.join(SITE, 'headline.json'), 'w'), indent=1, default=float)
for k, v in K.items():
    print(k, v)
print(items[['item', 'change', 'faster_than_pay']].to_string())
print(allitems[['kind', 'group', 'change', 'food_energy_share_2022', 'food_change', 'energy_change']].to_string())
print(sec.to_string())
print(tk[['item', 'avg_price_jan21', 'avg_price_sep26', 'change', 'median_change', 'quotes_jan21', 'quotes_sep26']].to_string())
