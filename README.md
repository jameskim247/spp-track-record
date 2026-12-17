# CurrentIQ | SPP Virtual Trading

December 4 and 5, 2026 were reconstructed after the fact using the frozen strategy. These historical simulations precede the forward paper record, which begins December 6, 2026.

**Systematic electricity-market trading research for capital and execution partners.**

CurrentIQ develops proprietary research and proposed daily portfolios for Southwest Power Pool (SPP) virtual trading. We are seeking a partner with qualified market access, execution capacity, collateral and an agreed risk mandate.

**[Read the investor brief (PDF)](data/docs/currentiq-spp-investor-brief.pdf)** · **[Explore the detailed overview](data/docs/spp-investor-overview.md)**

The investor brief and the daily ledger both report P&L after modeled SPP transaction fees. The brief covers the period through its stated cutoff. The ledger adds each newly settled day. Additional execution costs appear in the sensitivity analysis.

## Latest published paper results

January 1, 2023–December 15, 2026 · 1,445 priced days

| Portfolio | Modeled P&L | Maximum modeled drawdown |
| --- | ---: | ---: |
| **Core** | **$5,791,544** | **$305,406** |

### Annualized daily P&L Sharpe

**3.949** for the common comparison window **January 1, 2024–November 30, 2026** (1,065 daily observations). Calculated as mean modeled daily dollar P&L divided by its sample standard deviation, multiplied by √365, with a zero benchmark. Uses the transaction-fees-only P&L series.

### Annual results

| Period | Modeled P&L |
| --- | ---: |
| 2023 | $972,849 |
| 2024 | $1,608,799 |
| 2025 | $1,557,921 |
| 2026 through December 15 | $1,651,976 |
| **Total** | **$5,791,544** |

**Basis.** Hypothetical paper results, not executed trades. The ledger combines retrospective research and forward paper observations. Baseline P&L deducts transaction fees only: the SPP administrative fee and modeled allocations for revenue-neutrality uplift and make-whole payments. Posted rates are used where available, with flagged estimates for gaps. Execution effects are covered in the risk scenarios. Drawdown is calculated across the displayed daily modeled P&L. [Settlement reconciliation](data/core/reconciliation.csv)

## Data and verification

[Daily](data/core/daily.csv) · [Weekly](data/core/weekly.csv) · [Monthly](data/core/monthly.csv) · [Annual](data/core/summary.csv) · [Risk and stress tests](data/risk/stress.md)

Latest settled operating day **2026-12-15** · $4,102 modeled P&L. Pending results are excluded from the reported P&L.

Run `python3 scripts/verify.py` to check published-file bindings, calendar coverage, calculations and evidence.

## Explore a partnership

Start with the dated commitments and the forward record. If the strategy fits your desk, agree on a fixed evaluation protocol and independent receipt of proposed orders. Any capital allocation is a separate decision.

**James Kim, Ph.D. · CurrentIQ LLC · [james@currentiq.app](mailto:james@currentiq.app)** · [currentiq.app](https://currentiq.app)
