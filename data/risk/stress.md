# Risk and stress tests

The January 2022 through October 2026 backtest uses modeled price-taking awards, daily settlement rates where available, and assumed execution impact.

## Observed losses

| Measure | Dates | Modeled result |
|---|---|---:|
| Maximum drawdown | Full backtest | $318,210 |
| Worst operating day | 2024-07-09 | −$166,008 |
| Worst five consecutive days | 2024-07-06 to 2024-07-10 | −$195,682 |
| Worst seven consecutive days | 2022-06-06 to 2022-06-12 | −$234,582 |

INC exposure can lose when real-time prices rise above day-ahead prices. Prolonged real-time scarcity, thin execution depth and price revisions can produce losses beyond those observed in the backtest.

## Featured cases

| Case | Operating days in calculation | Cleared MWh | Modeled net P&L | Daily drawdown |
|---|---|---:|---:|---:|
| Winter Storm Elliott | 2022-12-21 to 2022-12-26 | 10,635 | $164,028 | $37,176 |
| July–September 2023 drawdown | 2023-06-29 to 2023-08-10 | 62,215 | −$318,210 | $318,210 |
| July 2024 loss cluster | 2024-07-06 to 2024-07-10 | 5,995 | −$195,682 | $200,020 |

**Winter Storm Elliott.** The opening operating day recorded −$37,176. The following five days recorded $201,203. The dates follow the [SPP storm review](https://spp.org/markets-operations/current-grid-conditions/december-2022-winter-storm-review/).

**July–September 2023.** From the 2023-06-28 peak through the 2023-08-10 trough, gross spread P&L was $42,314 and modeled charges and impact totaled $360,523. The portfolio recovered its 2023-06-28 equity peak on 2023-10-02.

**July 2024.** The worst day, 2024-07-09, recorded gross spread P&L of −$160,433. The drawdown reached its trough on 2024-07-10. The portfolio recovered its 2024-07-06 equity peak on 2024-10-20.

Case drawdown measures the peak-to-trough decline in cumulative modeled P&L at daily closes, starting at zero on entry to each window. Recovery uses the prior portfolio equity peak. Intraday exposure and funding requirements are outside the daily drawdown calculation.

The daily file follows the two loss cases through recovery. Rows marked `in_case_window=true` contribute to the case totals. An equity peak before the calculation window appears at zero on the daily curve. Each `source_proof_id` identifies the corresponding Core daily row. The drawdown fields in the CSVs are signed.

[Case summaries](stress.csv) · [Daily paths and recovery](stress_daily.csv)

## Additional execution costs

These scenarios use the investor brief’s January 2023 through October 2026 window. Each subtracts a flat charge per cleared MWh with volumes and modeled awards held constant.

| Added cost per cleared MWh | Annualized net P&L | Maximum drawdown |
|---:|---:|---:|
| $0.00 | $1,329,426 | $318,210 |
| $0.50 | $1,018,550 | $349,317 |
| $1.00 | $707,674 | $380,425 |

## Portfolio price and award sensitivity

Same-hour positions are grouped by balancing area and lagged relative-price correlation. The groups proxy for shared congestion exposure. Scenarios shift each group’s day-ahead prices by $1, $2 or $10/MWh per 50 MW of signed submitted volume. The combined scenario adds $1/MWh per 250 MW of same-hour signed submitted volume across each balancing area to the $2 group shock. Net offers lower day-ahead prices and net bids raise them.

The prices are hypothetical. The replay reapplies the −$150/MWh INC offer floor and the $2,000/MWh DEC bid cap, then recalculates awards, spreads and deductions. It holds real-time prices fixed and uses a single price adjustment based on submitted quantities. [SPP bid cap filing](https://www.spp.org/documents/50024/20170508_order%20no.%20831%20compliance%20filing_er17-1568.pdf#page=9)

| Scenario | Awarded MWh | Fill rate | Annualized net P&L | Maximum drawdown |
|---|---:|---:|---:|---:|
| Published baseline | 2,384,800 | 98.89% | $1,329,426 | $318,210 |
| $1/MWh per 50 MW | 2,384,800 | 98.89% | $1,140,958 | $334,967 |
| $2/MWh per 50 MW | 2,384,800 | 98.89% | $952,491 | $351,725 |
| $10/MWh per 50 MW | 2,384,800 | 98.89% | −$555,249 | $2,207,418 |
| $2/MWh per 50 MW + $1/MWh per 250 MW across the area | 2,384,800 | 98.89% | $116,541 | $491,266 |

[Daily execution scenarios](execution_daily.csv)

## Execution, collateral and cash settlement

Capacity at the published quantities is unverified. A participant’s collateral assessment needs the submitted orders, outstanding awards, unpaid settlement balances and the settlement calendar. Closed-day dollar P&L and drawdown measure portfolio performance. A credit facility also has to cover exposures that are still open and other activity in the participant’s account.

The paper record contains modeled awards and costs. Account balances, financing costs and price resettlements require separate evaluation.

[Published daily series](../core/daily.csv)
