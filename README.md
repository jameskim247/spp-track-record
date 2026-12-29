# CurrentIQ · SPP Virtual Trading

These strategies trade differences between day-ahead and real-time prices in the Southwest Power Pool.

**Simulated results · January 1, 2023 – December 28, 2026 · 1,458 days**  
After modeled price impact and settlement charges. The strategies were developed and ranked with knowledge of this history.

[One-page brief](investor-brief.pdf) · [Daily records and CSV guide](data/README.md) · [Methodology](methodology.md) · [All markets](https://github.com/jameskim247/currentiq-power-trading)

## Results

| Choice | P&L / year | Sharpe | ROC | Max drawdown | Worst day | Positive months |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **[Long + Short](data/portfolios/long-short/daily.csv)** | $3.65M | 5.06 | 89.1% | -8.2% | -$261K | 40 / 48 |
| **[All three](data/portfolios/balanced-long-short/daily.csv)** | $4.65M | 5.59 | 71.1% | -12.4% | -$264K | 41 / 48 |
| [Short](data/strategies/short/daily.csv) | $2.28M | 3.61 | 85.8% | -11.8% | -$261K | 42 / 48 |
| [Long](data/strategies/long/daily.csv) | $1.39M | 3.95 | 43.4% | -12.4% | -$84K | 40 / 48 |
| [Balanced](data/strategies/balanced/daily.csv) | $1.13M | 4.10 | 40.0% | -16.2% | -$169K | 38 / 48 |

P&L, Sharpe and return on capital (ROC) are annualized. Drawdown is measured against modeled funding. The first two rows led the ranking at the original selection date.

![Cumulative simulated trading P&L and drawdown for Long + Short and All three](assets/performance.png)

## Trading P&L by year

| Choice | 2023 | 2024 | 2025 | 2026 to Dec 28 | Total |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Long + Short | $3,230,130 | $3,699,700 | $3,847,849 | $3,818,640 | $14,596,319 |
| All three | $4,472,167 | $4,605,442 | $5,038,696 | $4,472,591 | $18,588,896 |
| Short | $1,099,254 | $2,561,627 | $2,842,954 | $2,608,226 | $9,112,061 |
| Long | $2,149,738 | $1,154,872 | $1,034,605 | $1,233,111 | $5,572,326 |
| Balanced | $1,319,214 | $1,054,318 | $1,415,489 | $718,965 | $4,507,986 |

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

[Daily IDs](data/decisions.csv) · [How to verify a result](data/README.md#decision-verification)
