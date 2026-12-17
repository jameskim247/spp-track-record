"""Refresh the README and risk reports from daily observations.

The investor overview and PDF are dated materials. Rebuild the self-contained
PDF explicitly with scripts/investor_materials.py using its pinned repository
inputs, and review the overview when refreshing its evidence. Intermediate
assets are temporary and must not be published. Routine publication must not
overwrite the reviewed documents.
"""
from datetime import date
from decimal import Decimal
from investor_materials import common_window_sharpe, number
from records import SERIES, performance, read_record
from risk import money, risk_files
from settlement import reconciliation

def generate(root):
    data = read_record(root)
    window = [r for r in data if r['date'] >= '2023-01-01' and r['status'] == 'settled']
    stats = performance(window)
    sharpe = common_window_sharpe(window)
    drawdown = money(abs(Decimal(stats['max_pnl_drawdown'])))
    end = date.fromisoformat(window[-1]['date'])
    end_label = f'{end:%B} {end.day}, {end.year}'
    risk = root/'data/risk'
    risk.mkdir(exist_ok=True)
    for filename, content in risk_files(data, root).items():
        (risk/filename).write_text(content,encoding='utf-8',newline='')
    (root/'data'/SERIES/'reconciliation.csv').write_text(reconciliation(root, data), encoding='utf-8', newline='')
    years = sorted({r['date'][:4] for r in window})
    annual = []
    for year in years:
        values = performance([r for r in window if r['date'].startswith(year)])
        period = f'{year} through {end:%B} {end.day}' if year == str(end.year) else year
        annual.append(f"| {period} | {money(values['total_pnl'])} |")
    template = "# CurrentIQ | SPP Virtual Trading\n\nDecember 4 and 5, 2026 were reconstructed after the fact using the frozen strategy. These historical simulations precede the forward paper record, which begins December 6, 2026.\n\n**Systematic electricity-market trading research for capital and execution partners.**\n\nCurrentIQ develops proprietary research and proposed daily portfolios for Southwest Power Pool (SPP) virtual trading. We are seeking a partner with qualified market access, execution capacity, collateral and an agreed risk mandate.\n\n**[Read the investor brief (PDF)](data/docs/currentiq-spp-investor-brief.pdf)** · **[Explore the detailed overview](data/docs/spp-investor-overview.md)**\n\nThe investor brief and the daily ledger both report P&L after modeled SPP transaction fees. The brief covers the period through its stated cutoff. The ledger adds each newly settled day. Additional execution costs appear in the sensitivity analysis.\n\n## Latest published paper results\n\nJanuary 1, 2023–{end_label} · {priced_days} priced days\n\n| Portfolio | Modeled P&L | Maximum modeled drawdown |\n| --- | ---: | ---: |\n| **Core** | **{total}** | **{drawdown}** |\n\n### Annualized daily P&L Sharpe\n\n**{common_sharpe}** for the common comparison window **January 1, 2024–November 30, 2026** ({sharpe_days} daily observations). Calculated as mean modeled daily dollar P&L divided by its sample standard deviation, multiplied by √365, with a zero benchmark. Uses the transaction-fees-only P&L series.\n\n### Annual results\n\n| Period | Modeled P&L |\n| --- | ---: |\n{annual_rows}\n| **Total** | **{total}** |\n\n**Basis.** Hypothetical paper results, not executed trades. The ledger combines retrospective research and forward paper observations. Baseline P&L deducts transaction fees only: the SPP administrative fee and modeled allocations for revenue-neutrality uplift and make-whole payments. Posted rates are used where available, with flagged estimates for gaps. Execution effects are covered in the risk scenarios. Drawdown is calculated across the displayed daily modeled P&L. [Settlement reconciliation](data/core/reconciliation.csv)\n\n## Data and verification\n\n[Daily](data/core/daily.csv) · [Weekly](data/core/weekly.csv) · [Monthly](data/core/monthly.csv) · [Annual](data/core/summary.csv) · [Risk and stress tests](data/risk/stress.md)\n\nLatest settled operating day **{latest_date}** · {latest_pnl} modeled P&L. Pending results are excluded from the reported P&L.\n\nRun `python3 scripts/verify.py` to check published-file bindings, calendar coverage, calculations and evidence.\n\n## Explore a partnership\n\nStart with the dated commitments and the forward record. If the strategy fits your desk, agree on a fixed evaluation protocol and independent receipt of proposed orders. Any capital allocation is a separate decision.\n\n**James Kim, Ph.D. · CurrentIQ LLC · [james@currentiq.app](mailto:james@currentiq.app)** · [currentiq.app](https://currentiq.app)\n"
    content = template.format(end_label=end_label, priced_days=f'{len(window):,}',
                              total=money(stats['total_pnl']), drawdown=drawdown,
                              common_sharpe=number(sharpe['value'], 3), sharpe_days=f"{sharpe['observations']:,}",
                              annual_rows='\n'.join(annual), latest_date=window[-1]['date'],
                              latest_pnl=money(window[-1]['pnl']))
    (root/'README.md').write_text(content, encoding='utf-8', newline='')
