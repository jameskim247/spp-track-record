# CurrentIQ · SPP Virtual Trading

These strategies trade differences between day-ahead and real-time prices in the Southwest Power Pool.

**Simulated results · January 1, 2023 – November 30, 2026 · 1,430 days**  
After modeled price impact and settlement charges. The strategies were developed and ranked with knowledge of this history.

[One-page brief](investor-brief.pdf) · [Daily records and CSV guide](data/README.md) · [Methodology](methodology.md) · [All markets](https://github.com/jameskim247/currentiq-power-trading)

## Results

| Choice | P&L / year | Sharpe | ROC | Max drawdown | Worst day | Positive months |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **[Long + Short](data/portfolios/long-short/daily.csv)** | $3.75M | 5.18 | 91.4% | -8.1% | -$261K | 40 / 47 |
| **[All three](data/portfolios/balanced-long-short/daily.csv)** | $4.75M | 5.68 | 71.8% | -12.3% | -$264K | 41 / 47 |
| [Short](data/strategies/short/daily.csv) | $2.36M | 3.72 | 88.6% | -11.8% | -$261K | 42 / 47 |
| [Long](data/strategies/long/daily.csv) | $1.42M | 3.98 | 44.1% | -12.4% | -$84K | 39 / 47 |
| [Balanced](data/strategies/balanced/daily.csv) | $1.13M | 4.06 | 39.8% | -16.2% | -$169K | 37 / 47 |

P&L, Sharpe and return on capital (ROC) are annualized. Drawdown is measured against modeled funding. The first two rows lead the full-period ranking.

A separate preliminary replay estimates a **$139,000 loss** for SPP Short on December 1–15. The amount awaits order and settlement verification and is excluded from these results.

![Cumulative simulated trading P&L and drawdown for Long + Short and All three](assets/performance.png)

## Trading P&L by year

| Choice | 2023 | 2024 | 2025 | 2026 to Nov 30 | Total |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Long + Short | $3,231,966 | $3,696,283 | $3,840,686 | $3,939,944 | $14,708,879 |
| All three | $4,474,479 | $4,596,097 | $5,031,185 | $4,491,424 | $18,593,185 |
| Short | $1,101,870 | $2,556,365 | $2,837,641 | $2,746,796 | $9,242,671 |
| Long | $2,149,545 | $1,156,501 | $1,035,878 | $1,214,884 | $5,556,809 |
| Balanced | $1,319,056 | $1,057,474 | $1,423,313 | $614,769 | $4,414,612 |

Dollar results cover only the dates shown. Individual years are not annualized. SPP market data inform system depth. Local response uses estimates derived from MISO.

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
