# Which marketing brings bookings at the lowest cost?

![Power BI dashboard for this project](dashboard.png)

See the [full write-up](https://nabeelyusufanalytics.shop/qibla/).

## The problem

A pilgrimage travel business spends money on several marketing channels. Which ones bring bookings at a price worth paying? **The data is synthetic**, shaped like a real business I worked for. No real customers or sales are included.

## Summary

I generated the data, then analysed it as I would a real company's records.

## Three key findings

1. **In the sample, a booking costs £46 through Google Search and £244 through Instagram.**
2. **Moving Instagram's £15,100 a year to Google Search would bring about 87 extra bookings**, even if Google's cost doubled.
3. **Bookings follow Ramadan**, so the busy season moves about 11 days earlier every year.

## Recommendation to management

Move the Instagram budget into Google Search, and plan staffing around the date of Ramadan instead of the calendar month.

## Method

- `generate.py` creates the sample data.
- `analyze.py` works out the cost per booking, seasonality and a forecast.

## Limits

The findings show the method, not the real company's results.

## Run it yourself

```
pip install -r ../requirements.txt
python generate.py
python analyze.py
```

## Tools

Python, Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

Generated data, so there is no third-party licence.
