# More data projects

Seven smaller projects, each answering one question. The larger ones have [their own repositories](https://github.com/nabeelyusuf?tab=repositories).

| Folder | Question | Finding | Data |
|---|---|---|---|
| [rent-or-buy](rent-or-buy) | [Is the mortgage cheaper than the rent?](https://nabeelyusufanalytics.shop/rentbuy/) | With a 10% deposit, buying a terraced house was cheaper than renting in 18 of 316 councils in 2026, down from 143 in December 2021. | Real: ONS, HM Land Registry, Bank of England |
| [prices-versus-pay](prices-versus-pay) | [Which prices rose faster than pay?](https://nabeelyusufanalytics.shop/inflation/) | 35 of 45 everyday costs rose faster than pay between January 2021 and September 2026. Olive oil rose 119%. | Real: ONS |
| [young-voter-gap](young-voter-gap) | [How far behind is young people's turnout?](https://nabeelyusufanalytics.shop/voting/) | 18 to 24-year-olds voted at half the rate of over-65s in 2024: 37% against 73%. | Real: House of Commons Library, Ipsos, ONS |
| [london-night-out](london-night-out) | [Is the night out losing to restaurants?](https://nabeelyusufanalytics.shop/nightlife/) | London has 30% fewer licensed clubs than in 2010, and 54% more licensed restaurants. | Real: ONS, Food Standards Agency |
| [markets-and-news](markets-and-news) | [How did markets react to the Iran news?](https://nabeelyusufanalytics.shop/events/) | In June 2025 oil jumped 7% in a day, then fell back within six sessions. | Real: Yahoo Finance, GDELT |
| [travel-bookings-synthetic](travel-bookings-synthetic) | [Which marketing brings bookings at the lowest cost?](https://nabeelyusufanalytics.shop/qibla/) | In the sample data, a booking cost £46 through Google Search and £244 through Instagram. | **Synthetic** |
| [spending-audit-synthetic](spending-audit-synthetic) | [Did a budget audit work?](https://nabeelyusufanalytics.shop/spending/) | Average monthly spending fell from £3,100 to £2,264 after the audit. | **Synthetic** |

Open a folder for its dashboard, key findings, recommendation and method. Each question links to the full write-up on my website.

![Rent or buy dashboard](rent-or-buy/dashboard.png)

## Notes

- **Synthetic** means I generated the data. No real customers, sales or bank records are in those folders.
- Raw downloads aren't included. The comment at the top of each script says which files it needs and how to run it, and `results/` holds the final numbers.
- `markets-and-news` has code only, because Yahoo's prices can't be republished.

## Tools

Python (pandas, numpy), Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licences

ONS, HM Land Registry and Food Standards Agency data: [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). House of Commons Library data: Open Parliament Licence. Bank of England and Ipsos figures are credited to their publishers.
