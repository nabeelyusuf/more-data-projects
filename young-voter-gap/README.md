# How far behind is young people's turnout?

![Power BI dashboard for this project](dashboard.png)

See the [full write-up](https://nabeelyusufanalytics.shop/voting/).

## The problem

A non-partisan charity wants to register more young voters, but it can't work everywhere. Where would it reach the most?

## Summary

I used turnout estimates by age for eight general elections, and population by age for 575 constituencies in England and Wales.

## Three key findings

1. **18 to 24-year-olds voted at half the rate of over-65s in 2024**: 37% against 73%.
2. **The gap has grown from 17 points in 2017 to 36 in 2024.**
3. **50 constituencies hold 1.05 million 18 to 24-year-olds**, a fifth of the total, and also have low turnout.

## Recommendation to management

Start in those 50 constituencies, beginning with Leeds Central and Headingley, Manchester Rusholme and Liverpool Riverside.

## Method

- `fetch_raw.sh` downloads the public files.
- `analyse.py` cleans them, compares age groups and ranks the constituencies.

## Limits

Turnout by age is a survey estimate from Ipsos, not an official count.

## Run it yourself

The comment at the top of each script says which files it needs and how to run it. Install the packages with `pip install -r ../requirements.txt`.

## Tools

Python, Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

House of Commons Library, Ipsos and ONS.
