# CurrentIQ · SPP Virtual Trading

These strategies trade differences between day-ahead and real-time prices in the Southwest Power Pool.

**Simulated results · January 1, 2023 – December 30, 2026 · 1,460 days**  
After modeled price impact and settlement charges. The strategies were developed and ranked with knowledge of this history.

[One-page brief](investor-brief.pdf) · [Daily records and CSV guide](data/README.md) · [Methodology](methodology.md) · [All markets](https://github.com/jameskim247/currentiq-power-trading)

## Results

| Choice | P&L / year | Sharpe | ROC | Max drawdown | Worst day | Positive months |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **[Long + Short](data/portfolios/long-short/daily.csv)** | $3.63M | 5.03 | 88.6% | -8.2% | -$261K | 40 / 48 |
| **[All three](data/portfolios/balanced-long-short/daily.csv)** | $4.63M | 5.57 | 70.8% | -12.4% | -$264K | 41 / 48 |
| [Short](data/strategies/short/daily.csv) | $2.26M | 3.57 | 85.1% | -11.8% | -$261K | 42 / 48 |
| [Long](data/strategies/long/daily.csv) | $1.39M | 3.95 | 43.3% | -12.4% | -$84K | 40 / 48 |
| [Balanced](data/strategies/balanced/daily.csv) | $1.13M | 4.11 | 40.1% | -16.2% | -$169K | 38 / 48 |

P&L, Sharpe and return on capital (ROC) are annualized. Drawdown is measured against modeled funding. The first two rows led the ranking at the original selection date.

![Cumulative simulated trading P&L and drawdown for Long + Short and All three](assets/performance.png)

## Trading P&L by year

| Choice | 2023 | 2024 | 2025 | 2026 to Dec 30 | Total |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Long + Short | $3,230,130 | $3,699,700 | $3,847,849 | $3,751,036 | $14,528,716 |
| All three | $4,472,167 | $4,605,442 | $5,038,696 | $4,419,983 | $18,536,289 |
| Short | $1,099,254 | $2,561,627 | $2,842,954 | $2,543,028 | $9,046,863 |
| Long | $2,149,738 | $1,154,872 | $1,034,605 | $1,230,680 | $5,569,894 |
| Balanced | $1,319,214 | $1,054,318 | $1,415,489 | $734,729 | $4,523,749 |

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
