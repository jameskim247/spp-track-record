# CurrentIQ | SPP Virtual Trading

Jan 1, 2022 to Dec 20, 2026 · 1,815 daily observations

Simulated P&L in USD.

[Investor brief (PDF)](data/docs/currentiq-spp-investor-brief.pdf) · [Investor overview](data/docs/spp-investor-overview.md)

| Cumulative P&L | Annualized Sharpe | Maximum drawdown | Worst day |
|---:|---:|---:|---:|
| **$8,033,253** | **3.867** | **-$305,406** | **-$165,894** |

![Cumulative P&L and drawdown](data/docs/assets/performance.svg)

## Annual results

| Year | P&L | Sharpe | Max drawdown | Worst day | Required capital | ROC |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | $2,226,761.08 | 4.640 | -$262,010 | -$147,500 | $651,545.58 | 351.45% |
| 2023 | $972,849.13 | 2.802 | -$305,406 | -$126,212 | $763,909.29 | 132.55% |
| 2024 | $1,608,798.90 | 4.071 | -$199,406 | -$165,894 | $552,534.89 | 300.22% |
| 2025 | $1,557,920.57 | 3.931 | -$186,034 | -$150,283 | $510,297.47 | 313.31% |
| 2026 YTD | $1,666,923.14 | 3.748 | -$237,997 | -$127,466 | $630,039.22 | 274.64% |

Capital includes operating cash and a risk reserve. ROC includes 4% annual interest on available cash.

Sharpe uses daily P&L and sample volatility, annualized by √365. Annual drawdowns reset each January.

## Data

[Daily](data/core/daily.csv) · [Weekly](data/core/weekly.csv) · [Monthly](data/core/monthly.csv) · [Annual](data/core/summary.csv) · [Capital and ROC](data/core/capital.csv) · [Performance](data/core/performance.csv)
