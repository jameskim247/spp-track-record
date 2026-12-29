# SPP · Methodology

[Results](README.md) · [Investor brief](investor-brief.pdf) · [CSV definitions](data/README.md)

**Simulation · January 1, 2023 – December 27, 2026**. These results replace the previous reporting format. Changes to strategy selection, sizing, clearing and charges make earlier series unsuitable for splicing into this record.

## Market inputs and coverage

A cleared demand bid buys at the day-ahead price and sells at the real-time price. A cleared supply offer sells day-ahead and buys back in real time. The simulation applies these differences to the awarded quantities before subtracting the modeled charges. Strategies may include hedges in the opposite direction.

- **Balanced** — Uses both day-ahead purchases and sales. Partial awards can leave a directional position.
- **Long** — Focuses on buying day-ahead where real-time prices are expected to be higher.
- **Short** — Focuses on selling day-ahead where real-time prices are expected to be lower.

The joint simulation uses the archived SPP auctions and daily charge schedule. System depth comes from disclosed bids. The model borrows the response between locations from MISO because the bid information used here lacks location names. SPP market data inform system depth. Local response uses estimates derived from MISO. We could not verify every input publication time.

**Order handling.** Each account sets price limits and nets opposing orders at the same location and hour before clearing. The [revision register](data/revisions.csv) pairs the [original decisions](https://github.com/jameskim247/spp-track-record/tree/bc715ad08d25ccce16ef5939a735d7cbb1520bb9/data) with revised execution IDs, including the starting account. Decision IDs identify the source orders. They do not date the revised calculation.

At full size, Long + Short kept **59%** of modeled gross P&L from January 2023 through November 2026, after SPP charges (32%) and estimated price impact (9%).

Price impact is the modeled change in clearing price caused by the submitted orders. A portfolio is evaluated as one account, including interacting orders and common charges. Its results cannot be reproduced by adding the component returns. Historical market data cannot establish actual incremental fills, participant-specific credit terms or final invoices.

## Capital and return

For the reference size, operating funding is the greater of a $1M planning floor and peak modeled collateral plus the shortfall from the high-water mark of settled cash before final liquidation. The risk reserve is twice the observed maximum trading drawdown. The floor is a study assumption, not a universal exchange minimum. Funding uses full-history information and may understate future needs.

| Choice | Operating | Reserve | Funding | Adverse P&L / year | Adverse Sharpe | Adverse ROC |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Long + Short | $3,432,154 | $669,354 | $4,101,508 | $2,145,524 | 3.46 | 49.16% |
| All three | $4,926,382 | $1,616,672 | $6,543,055 | $2,719,452 | 3.79 | 37.30% |
| Short | $2,032,692 | $626,431 | $2,659,123 | $1,200,996 | 2.18 | 43.14% |
| Long | $2,416,191 | $797,519 | $3,213,710 | $833,198 | 2.84 | 24.33% |
| Balanced | $1,904,102 | $915,078 | $2,819,179 | $650,361 | 2.66 | 21.36% |

Annualized trading ROC equals average daily trading P&L times 365 divided by modeled funding. Calendar returns use each period’s actual P&L over that same fixed denominator. Figures exclude interest, financing, business overhead, taxes, management fees and partner compensation. The adverse sensitivity uses a funding denominator at least as large as the reference case.

A hosted pilot requires a separate replay with the desk’s budget, trade increments, fees and credit terms. Any arrangement to share losses requires separate written terms.

## Selection and risk

The strategies were developed with knowledge of 2023–2026. We evaluated three individual strategies and four combinations. This page shows selected results, including at most two portfolios. The selection favors historical winners. The record provides no independent test of future profitability.

At selection, each calendar segment had to be profitable, as did the full record without its five largest daily gains. Maximum drawdown and worst daily loss could not exceed 20% and 10% of modeled funding. We also checked submission counts and required an adverse Sharpe of at least 1.0 and adverse trading ROC of at least 15%. The adverse scenario models reduced market depth and weaker trading results. It is a sensitivity test, not a loss bound.

The original choices were ordered by the geometric mean of ordinary and adverse Sharpe and trading ROC. Sharpe equals mean daily trading P&L divided by its sample standard deviation times the square root of 365. It includes zero days and does not adjust for serial correlation. Maximum drawdown is the largest decline in cumulative P&L from the preceding high, including a zero opening balance. Correlations use daily P&L on matching dates.

## Record verification

All results are modeled. Estimates and reconstructed orders may be included. [Verify a daily ID](data/README.md#decision-verification).
