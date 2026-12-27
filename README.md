# CurrentIQ · SPP Virtual Trading

These strategies trade differences between day-ahead and real-time prices in the Southwest Power Pool.

**Simulated results · January 1, 2023 – December 15, 2026 · 1,445 days**  
After modeled price impact and settlement charges. The strategies were developed and ranked with knowledge of this history.

[One-page brief](investor-brief.pdf) · [Daily records and CSV guide](data/README.md) · [Methodology](methodology.md) · [All markets](https://github.com/jameskim247/currentiq-power-trading)

## Results

| Choice | P&L / year | Sharpe | ROC | Max drawdown | Worst day | Positive months |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **[Long + Short](data/portfolios/long-short/daily.csv)** | $3.68M | 5.08 | 89.7% | -8.1% | -$261K | 40 / 48 |
| **[All three](data/portfolios/balanced-long-short/daily.csv)** | $4.67M | 5.58 | 70.6% | -12.3% | -$264K | 41 / 48 |
| [Short](data/strategies/short/daily.csv) | $2.30M | 3.63 | 86.5% | -11.8% | -$261K | 42 / 48 |
| [Long](data/strategies/long/daily.csv) | $1.40M | 3.96 | 43.6% | -12.4% | -$84K | 39 / 48 |
| [Balanced](data/strategies/balanced/daily.csv) | $1.12M | 4.05 | 39.6% | -16.2% | -$169K | 38 / 48 |

P&L, Sharpe and return on capital (ROC) are annualized. Drawdown is measured against modeled funding. The first two rows led the ranking at the original selection date.

![Cumulative simulated trading P&L and drawdown for Long + Short and All three](assets/performance.png)

## Trading P&L by year

| Choice | 2023 | 2024 | 2025 | 2026 to Dec 15 | Total |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Long + Short | $3,231,966 | $3,696,283 | $3,840,686 | $3,810,775 | $14,579,711 |
| All three | $4,474,479 | $4,596,097 | $5,031,185 | $4,373,227 | $18,474,988 |
| Short | $1,101,870 | $2,556,365 | $2,837,641 | $2,623,663 | $9,119,539 |
| Long | $2,149,545 | $1,156,501 | $1,035,878 | $1,209,197 | $5,551,122 |
| Balanced | $1,319,056 | $1,057,474 | $1,423,313 | $629,312 | $4,429,154 |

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
