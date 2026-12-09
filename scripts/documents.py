"""Refresh the README and risk reports from daily observations.

The investor overview and PDF are dated materials. Rebuild the self-contained
PDF explicitly with scripts/investor_materials.py using its pinned repository
inputs, and review the overview when refreshing its evidence. Intermediate
assets are temporary and must not be published. Routine publication must not
overwrite the reviewed documents.
"""
from datetime import date
from decimal import Decimal
from records import LIVE_START, SERIES, basis_for, performance, read_record
from risk import money, risk_files
from settlement import reconciliation

def generate(root):
    data = read_record(root)
    window = [r for r in data if r['date'] >= '2023-01-01' and r['status'] == 'settled']
    stats = performance(window)
    drawdown = money(abs(Decimal(stats['max_pnl_drawdown'])))
    end = date.fromisoformat(window[-1]['date'])
    end_label = f'{end:%B} {end.day}, {end.year}'
    cohorts = {name: sum(basis_for(r['date']) == name for r in window)
               for name in ('backtest', 'historical_replay', 'forward_paper')}
    risk = root/'data/risk'
    risk.mkdir(exist_ok=True)
    for filename, content in risk_files(data, root).items():
        (risk/filename).write_text(content,encoding='utf-8',newline='')
    (root/'data'/SERIES/'reconciliation.csv').write_text(reconciliation(root, data), encoding='utf-8', newline='')
    links = ' · '.join(f'[{label}](data/{SERIES}/{name}.csv)'
                       for label, name in (('Daily','daily'), ('Weekly','weekly'),
                                           ('Monthly','monthly'), ('Annual','summary')))
    forward = [r for r in data if r['date'] >= LIVE_START.isoformat()]
    decision = (f"Latest operating day **{forward[-1]['date']}** · {forward[-1]['status'].replace('_', ' ')}."
                if forward else 'Awaiting the first sealed decision.')
    settled = next((r for r in reversed(forward) if r['status']=='settled'),None)
    lines = ['# CurrentIQ | SPP Virtual Trading','','**Southwest Power Pool trading research for capital and execution partners.**','',
             '[December 8 investor overview](data/docs/spp-investor-overview.md) · [December 8 investor brief (PDF)](data/docs/currentiq-spp-investor-brief.pdf)','','## Latest published paper results','',
             f'January 1, 2023 through {end_label}. Hypothetical awards and modeled costs.','',
             '| Portfolio | Priced days | Modeled net P&L | Maximum drawdown |','|---|---:|---:|---:|']
    lines.append(f"| Core | {len(window):,} | {money(stats['total_pnl'])} | {drawdown} |")
    lines.extend(['', f"The combined total contains {cohorts['backtest']:,} backtest days, "
                  f"{cohorts['historical_replay']:,} historical-replay days and {cohorts['forward_paper']:,} "
                  'settled forward-paper days. These evidence cohorts remain distinct; the combined total is not a funded trading record. '
                  'December 4–5, 2026 are outside the record and are not assigned zero P&L.'])
    lines.extend(['','Core uses hypothetical 5–10 MW INC legs and 5 MW DEC legs. Net P&L uses published daily SPP settlement rates, the applicable administrative fee, and modeled execution impact. Missing uplift rates use flagged averages of up to 28 prior posted days where available. The forward paper record begins December 6, 2026. The reconciliation compares both calculations and tracks drawdown across the combined priced record. [Settlement reconciliation](data/core/reconciliation.csv)','','## Risk','',
                  'The risk report covers Winter Storm Elliott, the July–September 2023 drawdown, the July 2024 loss cluster, and sensitivity to execution costs. [Risk and stress tests](data/risk/stress.md)',
                  '','## Daily publications','',links,'',decision])
    if settled:
        lines.extend(['', f"Latest settled operating day **{settled['date']}** · {money(settled['pnl'])} modeled net P&L."])
    lines.extend(['','The CSVs report priced paper results. The coverage file lists unresolved dates. Proof files distinguish retrospective receipts from forward paper settlements. Volume sums MW across hourly legs. No-order days have a zero reported fill rate. [Record coverage](data/core/publication.json)','','## Partnership and verification','',
                  'CurrentIQ welcomes technical review with partners that have SPP market access, collateral and an agreed risk mandate. Contact [James Kim, PhD · CurrentIQ LLC](mailto:james@currentiq.app).','',
                  'Run `python3 scripts/verify.py` to check published-file bindings, calendar coverage and calculations.',''])
    (root/'README.md').write_text('\n'.join(lines),encoding='utf-8',newline='')
