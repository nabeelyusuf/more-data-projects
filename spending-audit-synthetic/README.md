# Did a budget audit work?

![Power BI dashboard for this project](dashboard.png)

See the [full write-up](https://nabeelyusufanalytics.shop/spending/).

## The problem

Someone reviews their spending and changes their habits. Did it work, and did it last? **The data is synthetic**: 18 months of made-up bank transactions.

## Summary

I compared the months before and after a budget audit on 1 February 2026.

## Three key findings

1. **Average monthly spending fell from £3,100 to £2,264**, a drop of 27%.
2. **The savings rate rose from 2% to 19%** of take-home pay.
3. **Coffees bought out fell from 29 to 5 a month.**

## Recommendation to management

Keep the automatic £600 saving on payday. The next place to save is transport, at £252 a month.

## Method

- `generate.py` creates the transactions, subscriptions and savings files.
- The dashboard works out the monthly averages before and after the audit.

## Limits

The data contains only the patterns I built in, so it shows the method, not a real person's results.

## Run it yourself

```
pip install -r ../requirements.txt
python generate.py
```

## Tools

Python, Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

Generated data, so there is no third-party licence.
