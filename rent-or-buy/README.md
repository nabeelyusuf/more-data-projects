# Is the mortgage cheaper than the rent?

![Power BI dashboard for this project](dashboard.png)

See the [full write-up](https://nabeelyusufanalytics.shop/rentbuy/).

## The problem

A lender wants to find renters who would save money every month by buying. In which councils is a mortgage on a typical home cheaper than renting the same kind of home?

## Summary

I compared monthly rents with repayments on a 90% mortgage over 25 years, for 316 councils in England and Wales, from January 2019 to September 2026.

## Three key findings

1. **Buying a flat is cheaper than renting one in 195 of 316 councils.**
2. **For terraced houses it is only 18 councils**, down from 143 in December 2021.
3. **Another 34 councils would cross over** if 2-year mortgage rates fell from 5.37% to 4.50%.

## Recommendation to management

Aim 90% mortgages for terraced houses at the 18 councils where buying is already cheaper, led by Newcastle, Boston and Middlesbrough, and get ready for the next 34.

## Method

- `prepare.py` joins rents, house prices and mortgage rates into one table.
- `analysis.py` works out the repayments and compares them with rents.
- `geo.py` makes the map outlines.

## Limits

It compares monthly payments only. It leaves out the deposit, fees, repairs and changes in house prices.

## Run it yourself

The comment at the top of each script says which files it needs and how to run it. Install the packages with `pip install -r ../requirements.txt`.

## Tools

Python, Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

ONS, HM Land Registry and Bank of England.
