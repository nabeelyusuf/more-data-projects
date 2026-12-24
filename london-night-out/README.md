# Is the night out losing to restaurants?

![Power BI dashboard for this project](dashboard.png)

See the [full write-up](https://nabeelyusufanalytics.shop/nightlife/).

## The problem

A London venue owner has to choose between late club nights and earlier evenings built around food. Which way is the market going?

## Summary

I combined ONS business counts, household spending and travel figures.

## Three key findings

1. **London has 30% fewer licensed clubs than in 2010** (710 down to 500), while licensed restaurants grew 54%.
2. **Only 32% of households now buy a drink out in a fortnight**, down from 42% in 2018/19.
3. **Households spend £4.97 on package holidays abroad for every £1 on drinks out**, up from £3.55 in 2018/19.

## Recommendation to management

Make a food-led evening the core of the week, and keep the late club night to one ticketed night.

## Method

- The `fetch_*.sh` scripts download the public files.
- The `clean_*.py` scripts turn them into tidy tables.
- `analyse.py` works out the final numbers.

## Limits

"Licensed clubs" includes social clubs as well as nightclubs. The figures count venues, not how busy they are.

## Run it yourself

The comment at the top of each script says which files it needs and how to run it. Install the packages with `pip install -r ../requirements.txt`.

## Tools

Python, Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

ONS and Food Standards Agency.
