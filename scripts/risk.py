"""Derive the risk page from the public Core daily record."""

from datetime import date, timedelta
from decimal import Decimal
from typing import NamedTuple

from records import csv_text, fmt, performance
from settlement import EXECUTION_SCENARIOS, read_settlement

START = '2023-01-01'
BACKTEST_START = '2022-01-01'
END = '2026-10-31'


class RiskCase(NamedTuple):
    case_id: str
    name: str
    start: str
    end: str
    recovery_peak: str = ''


FEATURED_CASES = (
    RiskCase('elliott-2022', 'Winter Storm Elliott', '2022-12-21', '2022-12-26'),
    RiskCase('july-september-2023-drawdown', 'July–September 2023 drawdown',
             '2023-07-06', '2023-08-20', '2023-07-05'),
    RiskCase('july-2024-loss-cluster', 'July 2024 loss cluster',
             '2024-07-06', '2024-07-10', '2024-07-06'),
)
EXECUTION = ('scenario', 'date', 'placed_mw', 'awarded_mw', 'gross_pnl', 'market_charges',
             'pnl', 'source_proof_id')
RISK_SUMMARY = ('case_id', 'case_name', 'start_date', 'end_date', 'calendar_days',
                'placed_mw', 'awarded_mw', 'gross_pnl', 'pnl', 'max_pnl_drawdown',
                'worst_date', 'worst_day_pnl', 'peak_date', 'trough_date', 'recovery_date')
RISK_DAILY = ('case_id', 'date', 'in_case_window', 'placed_mw', 'awarded_mw', 'gross_pnl',
              'pnl', 'cumulative_pnl', 'pnl_drawdown', 'source_proof_id')


def historical_window(rows):
    return [r for r in rows if START <= r['date'] <= END]


def money(value):
    amount = Decimal(value)
    prefix = '−$' if amount < 0 else '$'
    return prefix + f'{abs(amount):,.0f}'


def total(rows, field='pnl'):
    return sum(Decimal(r[field]) for r in rows)


def worst_run(rows, length):
    return min((rows[i:i+length] for i in range(len(rows)-length+1)), key=total)


def case_rows(history, case):
    equity = Decimal(0)
    high = equity
    recovery_level = equity
    recovery = ''
    path = []
    start = case.recovery_peak or case.start
    for source in history:
        day = source['date']
        if day < start:
            continue
        if not case.recovery_peak and day > case.end:
            break
        if day >= case.start:
            equity += Decimal(source['pnl'])
        if day == case.recovery_peak:
            recovery_level = equity
        high = max(high, equity)
        path.append(dict(
            case_id=case.case_id, date=day,
            in_case_window='true' if case.start <= day <= case.end else 'false',
            **{k: source[k] for k in ('placed_mw', 'awarded_mw', 'gross_pnl', 'pnl')},
            cumulative_pnl=fmt(equity), pnl_drawdown=fmt(equity-high),
            source_proof_id=source['proof_id'],
        ))
        if case.recovery_peak and day > case.end and equity >= recovery_level:
            recovery = day
            break
    included = [r for r in path if r['in_case_window'] == 'true']
    worst = min(included, key=lambda row: Decimal(row['pnl']))
    trough = min(included, key=lambda row: Decimal(row['pnl_drawdown']))
    summary = dict(
        case_id=case.case_id, case_name=case.name, start_date=case.start, end_date=case.end,
        calendar_days=len(included),
        **{k: fmt(total(included,k)) for k in ('placed_mw', 'awarded_mw', 'gross_pnl', 'pnl')},
        max_pnl_drawdown=trough['pnl_drawdown'], worst_date=worst['date'], worst_day_pnl=worst['pnl'],
        peak_date=case.recovery_peak, trough_date=trough['date'], recovery_date=recovery,
    )
    return summary, path


def recovery_text(case, end_date):
    peak, recovery = case['peak_date'], case['recovery_date']
    if recovery:
        return f"The portfolio recovered its {peak} equity peak on {recovery}."
    return f"The {peak} equity peak remained unrecovered through {end_date}."


def updated_case_windows(history):
    equity = high = loss = Decimal(0)
    high_date = '2022-12-31'
    for row in history:
        day = row['date']
        if not '2023-01-01' <= day <= '2023-09-30':
            continue
        equity += Decimal(row['pnl'])
        if equity > high:
            high, high_date = equity, day
        if day >= '2023-07-01' and high - equity > loss:
            loss, peak, trough = high - equity, high_date, day
    _, summer, _ = FEATURED_CASES
    if loss:
        first = (date.fromisoformat(peak) + timedelta(days=1)).isoformat()
        summer = summer._replace(start=first, end=trough, recovery_peak=peak)
    return FEATURED_CASES[0], summer, FEATURED_CASES[2]


def execution_rows(root, rows):
    for row in historical_window(rows):
        for label, scenario in read_settlement(root, row['date'])['execution'].items():
            yield dict(scenario=label, date=row['date'], placed_mw=row['placed_mw'],
                       source_proof_id=row['proof_id'],
                       **{k: scenario[k] for k in ('awarded_mw', 'gross_pnl', 'market_charges', 'pnl')})


def risk_files(rows, root):
    history = [r for r in rows if BACKTEST_START <= r['date'] <= END]
    summaries, paths = zip(*(case_rows(history, case) for case in updated_case_windows(history)))
    executions = list(execution_rows(root, rows))
    return {
        'stress.csv': csv_text(RISK_SUMMARY, summaries),
        'stress_daily.csv': csv_text(RISK_DAILY, (row for path in paths for row in path)),
        'execution_daily.csv': csv_text(EXECUTION, executions),
        'stress.md': stress_report(rows, history, summaries, paths, executions),
    }


def stress_report(rows, history, summaries, paths, executions):
    summary = performance(history)
    worst = min(history, key=lambda r: Decimal(r['pnl']))
    five, seven = (worst_run(history, n) for n in (5, 7))
    lines = [
        '# Risk and stress tests',
        '',
        'The January 2022 through October 2026 backtest uses modeled price-taking awards, and deducts the administrative fee, revenue-neutrality uplift, and make-whole allocations using posted rates where available.',
        '',
        '## Observed losses',
        '',
        '| Measure | Dates | Modeled result |',
        '|---|---|---:|',
        f"| Maximum drawdown | Full backtest | {money(abs(Decimal(summary['max_pnl_drawdown'])))} |",
        f"| Worst operating day | {worst['date']} | {money(worst['pnl'])} |",
        f"| Worst five consecutive days | {five[0]['date']} to {five[-1]['date']} | {money(total(five))} |",
        f"| Worst seven consecutive days | {seven[0]['date']} to {seven[-1]['date']} | {money(total(seven))} |",
        '',
        'INC exposure can lose when real-time prices rise above day-ahead prices. Prolonged real-time scarcity, thin execution depth and price revisions can produce losses beyond those observed in the backtest.',
        '',
        '## Featured cases',
        '',
        '| Case | Operating days in calculation | Cleared MWh | Modeled net P&L | Daily drawdown |',
        '|---|---|---:|---:|---:|',
    ]
    for case in summaries:
        volume = Decimal(case['awarded_mw'])
        drawdown = abs(Decimal(case['max_pnl_drawdown']))
        lines.append(f"| {case['case_name']} | {case['start_date']} to {case['end_date']} | "
                     f"{volume:,.0f} | {money(case['pnl'])} | {money(drawdown)} |")
    elliott = paths[0]
    _, summer_2023, summer_2024 = summaries
    gross_2023 = Decimal(summer_2023['gross_pnl'])
    costs_2023 = gross_2023 - Decimal(summer_2023['pnl'])
    recovery_2023 = recovery_text(summer_2023, history[-1]['date'])
    recovery_2024 = recovery_text(summer_2024, history[-1]['date'])
    worst_july = next(r for r in paths[2] if r['date'] == summer_2024['worst_date'])
    lines.extend([
        '',
        '**Winter Storm Elliott.** '
        f"The opening operating day recorded {money(elliott[0]['pnl'])}. "
        f"The following five days recorded {money(total(elliott[1:]))}. "
        'The dates follow the [SPP storm review](https://spp.org/markets-operations/current-grid-conditions/december-2022-winter-storm-review/).',
        '',
        '**July–September 2023.** '
        f"From the {summer_2023['peak_date']} peak through the {summer_2023['trough_date']} trough, gross spread P&L was {money(gross_2023)} "
        f"and modeled settlement charges totaled {money(costs_2023)}. {recovery_2023}",
        '',
        '**July 2024.** '
        f"The worst day, {worst_july['date']}, recorded gross spread P&L of {money(worst_july['gross_pnl'])}. "
        f"The drawdown reached its trough on {summer_2024['trough_date']}. {recovery_2024}",
        '',
        'Case drawdown measures the peak-to-trough decline in cumulative modeled P&L at daily closes, starting at zero on entry to each window. Recovery uses the prior portfolio equity peak. Intraday exposure and funding requirements are outside the daily drawdown calculation.',
        '',
        'The daily file follows the two loss cases through recovery. Rows marked `in_case_window=true` contribute to the case totals. An equity peak before the calculation window appears at zero on the daily curve. Each `source_proof_id` identifies the corresponding Core daily row. The drawdown fields in the CSVs are signed.',
        '',
        '[Case summaries](stress.csv) · [Daily paths and recovery](stress_daily.csv)',
        '',
        '## Additional execution costs',
        '',
        'These scenarios use the investor brief’s January 2023 through October 2026 window. Each subtracts a flat charge per cleared MWh with volumes and modeled awards held constant.',
        '',
        '| Added cost per cleared MWh | Annualized net P&L | Maximum drawdown |',
        '|---:|---:|---:|',
    ])
    window = historical_window(rows)
    for rate in map(Decimal, ('0', '0.50', '1.00')):
        adjusted = [dict(r,pnl=str(Decimal(r['pnl'])-rate*Decimal(r['awarded_mw']))) for r in window]
        stats = performance(adjusted)
        lines.append(f"| ${rate:.2f} | {money(stats['annualized_pnl'])} | {money(abs(Decimal(stats['max_pnl_drawdown'])))} |")
    lines.extend([
        '', '## Portfolio price and award sensitivity', '',
        'Same-hour positions are grouped by balancing area and lagged relative-price correlation. The groups proxy for shared congestion exposure. Scenarios shift each group’s day-ahead prices by $1, $2 or $10/MWh per 50 MW of signed submitted volume. The combined scenario adds $1/MWh per 250 MW of same-hour signed submitted volume across each balancing area to the $2 group shock. Net offers lower day-ahead prices and net bids raise them.',
        '',
        'The prices are hypothetical. The replay reapplies the −$150/MWh INC offer floor and the $2,000/MWh DEC bid cap, then recalculates awards, spreads and deductions. It holds real-time prices fixed and uses a single price adjustment based on submitted quantities. [SPP bid cap filing](https://www.spp.org/documents/50024/20170508_order%20no.%20831%20compliance%20filing_er17-1568.pdf#page=9)',
        '',
        '| Scenario | Awarded MWh | Fill rate | Annualized net P&L | Maximum drawdown |',
        '|---|---:|---:|---:|---:|',
    ])
    scenarios = [('', 'Published baseline')]
    for key, (shock, area_shock) in EXECUTION_SCENARIOS.items():
        label = f'${shock}/MWh per 50 MW'
        if area_shock:
            label += f' + ${area_shock}/MWh per 250 MW across the area'
        scenarios.append((key, label))
    for key, label in scenarios:
        selected = [r for r in executions if r['scenario'] == key] if key else window
        stats = performance([dict(r, status='settled') for r in selected])
        awarded, placed = total(selected, 'awarded_mw'), total(selected, 'placed_mw')
        lines.append(f"| {label} | {awarded:,.0f} | {awarded/placed:.2%} | {money(stats['annualized_pnl'])} | {money(abs(Decimal(stats['max_pnl_drawdown'])))} |")
    lines.extend(['', '[Daily execution scenarios](execution_daily.csv)'])
    lines.extend([
        '',
        '## Execution, collateral and cash settlement',
        '',
        'Capacity at the published quantities is unverified. A participant’s collateral assessment needs the submitted orders, outstanding awards, unpaid settlement balances and the settlement calendar. Closed-day dollar P&L and drawdown measure portfolio performance. A credit facility also has to cover exposures that are still open and other activity in the participant’s account.',
        '',
        'The paper record contains modeled awards and costs. Account balances, financing costs and price resettlements require separate evaluation.',
        '',
        '[Published daily series](../core/daily.csv)',
        '',
    ])
    return '\n'.join(lines)
