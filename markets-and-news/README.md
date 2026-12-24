# How did markets react to the Iran news?

![Power BI dashboard for this project](dashboard.png)

See the [full write-up](https://nabeelyusufanalytics.shop/events/).

## The problem

An airline can protect itself against rising fuel prices, but doing that after every news scare is expensive. Which shocks actually last?

## Summary

I looked at how 18 markets moved around eight US-Iran news events, from April 2024 to July 2026.

## Three key findings

1. **Markets react fast.** Oil moved within its first trading hour in five of the seven events with hourly data.
2. **Most jumps faded.** In June 2025, Brent oil rose 7.0%, then fell back below its earlier price within six sessions.
3. **The moves lasted when shipping through Hormuz was hit.** After February 2026, Brent was 38% higher ten sessions later.

## Recommendation to management

Buy protection against higher fuel prices only when shipping through Hormuz is threatened.

## Method

- The `fetch_*.py` scripts download prices and news volumes.
- `analyze.py` runs the event study, which removes the movement each market would normally have made.

## Limits

Eight events is a small number, so treat this as a pattern, not a rule. The price data may contain gaps.

## Run it yourself

The comment at the top of each script says which files it needs and how to run it. Install the packages with `pip install -r ../requirements.txt`.

## Tools

Python, Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

Yahoo Finance (used for analysis only) and GDELT. Prices are not included here because they can't be republished.
