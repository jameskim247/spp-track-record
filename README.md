# CurrentIQ · SPP Virtual Trading

These strategies trade differences between day-ahead and real-time prices in the Southwest Power Pool.

**Simulated results · January 1, 2023 – December 26, 2026 · 1,456 days**  
After modeled price impact and settlement charges. The strategies were developed and ranked with knowledge of this history.

Recent results include estimates. [Dates and basis](methodology.md#recent-results)

[One-page brief](investor-brief.pdf) · [Daily records and CSV guide](data/README.md) · [Methodology](methodology.md) · [All markets](https://github.com/jameskim247/currentiq-power-trading)

## Results

| Choice | P&L / year | Sharpe | ROC | Max drawdown | Worst day | Positive months |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **[Long + Short](data/portfolios/long-short/daily.csv)** | $3.66M | 5.06 | 89.1% | -8.1% | -$261K | 40 / 48 |
| **[All three](data/portfolios/balanced-long-short/daily.csv)** | $4.65M | 5.59 | 70.4% | -12.3% | -$264K | 41 / 48 |
| [Short](data/strategies/short/daily.csv) | $2.28M | 3.61 | 85.7% | -11.8% | -$261K | 42 / 48 |
| [Long](data/strategies/long/daily.csv) | $1.40M | 3.96 | 43.5% | -12.4% | -$84K | 40 / 48 |
| [Balanced](data/strategies/balanced/daily.csv) | $1.13M | 4.10 | 40.0% | -16.2% | -$169K | 38 / 48 |

P&L, Sharpe and return on capital (ROC) are annualized. Drawdown is measured against modeled funding. The first two rows led the ranking at the original selection date.

![Cumulative simulated trading P&L and drawdown for Long + Short and All three](assets/performance.png)

## Trading P&L by year

| Choice | 2023 | 2024 | 2025 | 2026 to Dec 26 | Total |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Long + Short | $3,231,966 | $3,696,283 | $3,840,686 | $3,824,210 | $14,593,145 |
| All three | $4,474,479 | $4,596,097 | $5,031,185 | $4,464,832 | $18,566,593 |
| Short | $1,101,870 | $2,556,365 | $2,837,641 | $2,612,584 | $9,108,460 |
| Long | $2,149,545 | $1,156,501 | $1,035,878 | $1,234,188 | $5,576,113 |
| Balanced | $1,319,056 | $1,057,474 | $1,423,313 | $711,267 | $4,511,109 |

Dollar results cover only the dates shown. Individual years are not annualized.

## Daily P&L correlation

| Strategy | Balanced | Long | Short |
| :--- | ---: | ---: | ---: |
| Balanced | — | +0.36 | +0.08 |
| Long | +0.36 | — | -0.00 |
| Short | +0.08 | -0.00 | — |

The portfolios model all component orders in the same auction. They are alternatives to the individual strategies and overlap with them. Low average correlation can coexist with large losses on the same day.

## Hosting a strategy or portfolio

[Contact James Kim, PhD](mailto:info@currentiq.app) to evaluate a complete strategy or portfolio at your desk’s proposed size. A smaller pilot requires its own execution and funding review.

Historical simulations do not establish achievable fills or future returns. [CurrentIQ](https://currentiq.app/)

[Daily commitments](commitments.csv) link simulated results to decisions recorded before the bidding cutoff. [How to verify](data/README.md#decision-verification)
