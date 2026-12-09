# CurrentIQ | SPP Virtual Trading

**Southwest Power Pool trading research for capital and execution partners.**

[December 8 investor overview](data/docs/spp-investor-overview.md) · [December 8 investor brief (PDF)](data/docs/currentiq-spp-investor-brief.pdf)

## Latest published paper results

January 1, 2023 through December 8, 2026. Hypothetical awards and modeled costs.

| Portfolio | Priced days | Modeled net P&L | Maximum drawdown |
|---|---:|---:|---:|
| Core | 1,436 | $5,201,105 | $318,210 |

The combined total contains 1,400 backtest days, 33 historical-replay days and 3 settled forward-paper days. These evidence cohorts remain distinct; the combined total is not a funded trading record. December 4–5, 2026 are outside the record and are not assigned zero P&L.

Core uses hypothetical 5–10 MW INC legs and 5 MW DEC legs. Net P&L uses published daily SPP settlement rates, the applicable administrative fee, and modeled execution impact. Missing uplift rates use flagged averages of up to 28 prior posted days where available. The forward paper record begins December 6, 2026. The reconciliation compares both calculations and tracks drawdown across the combined priced record. [Settlement reconciliation](data/core/reconciliation.csv)

## Risk

The risk report covers Winter Storm Elliott, the July–September 2023 drawdown, the July 2024 loss cluster, and sensitivity to execution costs. [Risk and stress tests](data/risk/stress.md)

## Daily publications

[Daily](data/core/daily.csv) · [Weekly](data/core/weekly.csv) · [Monthly](data/core/monthly.csv) · [Annual](data/core/summary.csv)

Latest operating day **2026-12-10** · pending settlement.

Latest settled operating day **2026-12-08** · $3,171 modeled net P&L.

The CSVs report priced paper results. The coverage file lists unresolved dates. Proof files distinguish retrospective receipts from forward paper settlements. Volume sums MW across hourly legs. No-order days have a zero reported fill rate. [Record coverage](data/core/publication.json)

## Partnership and verification

CurrentIQ welcomes technical review with partners that have SPP market access, collateral and an agreed risk mandate. Contact [James Kim, PhD · CurrentIQ LLC](mailto:james@currentiq.app).

Run `python3 scripts/verify.py` to check published-file bindings, calendar coverage and calculations.
