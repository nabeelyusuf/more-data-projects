# Which prices rose faster than pay?

![Power BI dashboard for this project](dashboard.png)

See the [full write-up](https://nabeelyusufanalytics.shop/inflation/).

## The problem

Shoppers notice when everyday costs rise faster than their wages. If a supermarket can only match prices on a few products, which should they be?

## Summary

I compared 45 everyday costs with average pay from January 2021 to September 2026.

## Three key findings

1. **35 of 45 everyday costs rose faster than pay**, which went up 32.4%. That includes 25 of 29 food items.
2. **Olive oil (+119%) and gas (+108%) more than doubled.**
3. **Households with a mortgage were hit hardest**: their costs rose 40.0%, against a 31.6% rise in pay.

## Recommendation to management

Put olive oil, spreads, sugar, eggs, beef, pasta and whole milk first on a price-match list. Bread, rice and fresh fruit rose slower than pay and can be left off.

## Method

- `clean_mm23.py` pulls the price series out of the ONS file.
- `analyse.py` compares each price with pay and looks at different kinds of household.

## Limits

Pay covers Great Britain and prices cover the UK. January 2021 was a lockdown month, which affects average pay.

## Run it yourself

The comment at the top of each script says which files it needs and how to run it. Install the packages with `pip install -r ../requirements.txt`.

## Tools

Python, Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

Office for National Statistics.
