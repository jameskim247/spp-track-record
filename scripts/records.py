"""Core CSV schema, evidence cohorts, and deterministic reporting calculations."""

import csv
import hashlib
import io
import json
import math
import os
import statistics
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERIES = 'core'
COHORTS = (
    ('backtest', '2022-01-01', '2026-10-31'),
    ('historical_replay', '2026-11-01', '2026-12-03'),
    ('forward_paper', '2026-12-06', None),
)
LIVE_START = date.fromisoformat(COHORTS[-1][1])
DAILY_VALUES = ('pnl', 'gross_pnl', 'cumulative_pnl', 'pnl_drawdown',
                'placed_mw', 'awarded_mw', 'fill_rate')
DAILY = ('date', 'signal_date', 'status', *DAILY_VALUES,
         'settlement_proof_id', 'proof_id')
COUNTS = ('calendar_days', 'settled_days', 'pending_days', 'missing_days',
          'unverified_days', 'out_of_record_days')
VOLUME = ('placed_mw', 'awarded_mw', 'fill_rate')
PERIOD = ('period_start', 'period_end', 'status', *COUNTS, *VOLUME,
          'pnl', 'mean_day_pnl', 'worst_day_pnl', 'proof_id')
SUMMARY = ('year', 'start_date', 'end_date', 'status', *COUNTS, *VOLUME,
           'total_pnl', 'gross_pnl', 'mean_day_pnl', 'worst_day_pnl',
           'annualized_pnl', 'annualized_pnl_mean_to_stdev', 'max_pnl_drawdown',
           'latest_settled_date', 'proof_id')
STATUSES = ('settled', 'pending_settlement', 'missing_decision', 'unverified_decision')


def read(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def csv_text(fields, rows):
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def proved(row):
    # Hash the canonical CSV field strings so the digest survives any CSV reader.
    row = {key: str(value) for key, value in row.items()}
    return {**row, 'proof_id': sha256(json_bytes(row))}


def publication(rows):
    return {'cohorts': [dict(basis=basis, start_date=start, end_date=end)
                        for basis, start, end in COHORTS],
            'market_timezone': 'America/Chicago',
            'pnl_basis': 'after_modeled_spp_settlement_charges',
            'schema_version': 6,
            'market_charge_basis': 'posted_daily_rates_with_flagged_proxies',
            'daily_scope': 'priced_paper_results',
            'zero_order_fill_rate': 0,
            'unresolved_days': [{k:r[k] for k in ('date', 'status', 'placed_mw')}
                                for r in rows if r['status'] != 'settled'],
            'volume_basis': 'sum_of_modeled_hourly_leg_mw'}


def basis_for(day):
    for basis, start, end in COHORTS:
        if day >= start and (end is None or day <= end):
            return basis
    raise ValueError(f'Operating date outside documented cohorts: {day}')


def fmt(value, places=6):
    return format(value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), 'f')


def fill_rate(placed, awarded):
    if placed == '' or awarded == '':
        return ''
    if Decimal(placed) == 0:
        return '0.00000000'
    return fmt(Decimal(awarded) / Decimal(placed), 8)


def daily_rows(inputs):
    """Derive the public curve and row hashes from daily financial observations."""
    prior_basis = None
    equity = peak = Decimal(0)
    complete = True
    for fields in inputs:
        row = {k: fields[k] for k in DAILY
               if k not in ('cumulative_pnl', 'pnl_drawdown', 'proof_id')}
        curve_basis = 'forward_paper' if basis_for(row['date']) == 'forward_paper' else 'historical'
        if curve_basis != prior_basis:
            equity = peak = Decimal(0)
            complete = True
            prior_basis = curve_basis
        row['cumulative_pnl'] = row['pnl_drawdown'] = ''
        complete = complete and row['status'] == 'settled'
        if complete:
            equity += Decimal(row['pnl'])
            peak = max(peak, equity)
            row['cumulative_pnl'] = fmt(equity)
            row['pnl_drawdown'] = fmt(equity - peak)
        yield proved(row)


def private_state():
    path = os.environ.get('SPP_PUBLICATION_STATE')
    return Path(path) if path else None


def public_unresolved(root, priced):
    settled = {r['date'] for r in priced}
    committed = {p.stem for p in (root/'proof/core/commitments').glob('*.json')}
    last = date.fromisoformat(max(settled | committed))
    day = LIVE_START
    while day <= last:
        ds = day.isoformat()
        if ds not in settled:
            # A dated commitment establishes pending status. Without one the
            # public evidence cannot distinguish a missed from an unverified bid.
            status = 'pending_settlement' if ds in committed else 'unknown_decision'
            yield dict(date=ds, status=status, placed_mw='')
        day += timedelta(days=1)


def read_record(root):
    dest = root/'data'/SERIES
    rows = read(dest/'daily.csv')
    state = private_state()
    unresolved = (json.loads(state.read_bytes())['unresolved_days']
                  if state is not None else public_unresolved(root, rows))
    for item in unresolved:
        row = dict.fromkeys(DAILY, '')
        row.update(item, signal_date=(date.fromisoformat(item['date']) - timedelta(days=1)).isoformat())
        rows.append(proved({key:row[key] for key in DAILY if key != 'proof_id'}))
    return sorted(rows, key=lambda row:row['date'])


def performance(rows):
    vals = [Decimal(row['pnl']) for row in rows if row['status'] == 'settled']
    if not vals:
        return dict.fromkeys(('total_pnl', 'mean_day_pnl', 'worst_day_pnl', 'annualized_pnl',
                              'annualized_pnl_mean_to_stdev', 'max_pnl_drawdown'), '')
    equity = peak = drawdown = Decimal(0)
    for val in vals:
        equity += val
        peak = max(peak, equity)
        drawdown = min(drawdown, equity - peak)
    mean = equity / len(vals)
    stdev = statistics.stdev(map(float, vals)) if len(vals) > 1 else 0
    return dict(total_pnl=fmt(equity, 2), mean_day_pnl=fmt(mean),
                worst_day_pnl=fmt(min(vals), 2), annualized_pnl=fmt(365 * mean, 2),
                annualized_pnl_mean_to_stdev=f'{float(mean)/stdev*math.sqrt(365):.6f}' if stdev else '',
                max_pnl_drawdown=fmt(drawdown, 2))


def aggregates(rows, interval):
    groups = defaultdict(list)
    for row in rows:
        day = date.fromisoformat(row['date'])
        if interval == 'weekly':
            key = day - timedelta(days=day.weekday())
        elif interval == 'monthly':
            key = day.replace(day=1)
        else:
            key = day.year
        groups[key].append(row)

    for key, items in sorted(groups.items()):
        first, last = items[0]['date'], items[-1]['date']
        calendar_days = (date.fromisoformat(last) - date.fromisoformat(first)).days + 1
        priced = [r for r in items if r['status'] == 'settled']
        pending = sum(r['status'] == 'pending_settlement' for r in items)
        if len(priced) == calendar_days:
            status = 'settled'
        elif priced:
            status = 'partial'
        else:
            status = 'pending_settlement' if pending else 'unresolved'

        def sum_volume(field):
            if not priced or any(r[field] == '' for r in priced):
                return ''
            return fmt(sum(Decimal(r[field]) for r in priced))

        placed, awarded = map(sum_volume, ('placed_mw', 'awarded_mw'))
        shared = dict(status=status, calendar_days=calendar_days, settled_days=len(priced),
                      pending_days=pending, missing_days=sum(r['status'] == 'missing_decision' for r in items),
                      unverified_days=sum(r['status'] == 'unverified_decision' for r in items),
                      out_of_record_days=calendar_days - len(items),
                      placed_mw=placed, awarded_mw=awarded, fill_rate=fill_rate(placed, awarded))
        stats = performance(items)
        if interval == 'summary':
            gross = fmt(sum(Decimal(r['gross_pnl']) for r in priced), 2) if priced else ''
            yield proved(dict(year=key, start_date=first, end_date=last, **shared, **stats,
                              gross_pnl=gross, latest_settled_date=priced[-1]['date'] if priced else ''))
        else:
            yield proved(dict(period_start=first, period_end=last, **shared, pnl=stats['total_pnl'],
                              mean_day_pnl=stats['mean_day_pnl'], worst_day_pnl=stats['worst_day_pnl']))


def write_tables(root, rows):
    dest = root/'data'/SERIES
    dest.mkdir(parents=True, exist_ok=True)
    priced = [r for r in rows if r['status'] == 'settled']
    (dest/'daily.csv').write_text(csv_text(DAILY, priced), encoding='utf-8', newline='')
    report_rows = [r for r in rows if r['date'] <= priced[-1]['date']]
    for interval, fields in (('weekly', PERIOD), ('monthly', PERIOD), ('summary', SUMMARY)):
        (dest/(interval+'.csv')).write_text(csv_text(fields, aggregates(report_rows, interval)),
                                           encoding='utf-8', newline='')
    state = private_state()
    if state is not None:
        staging = state.with_suffix('.tmp')
        staging.write_bytes(json_bytes(publication(rows)) + b'\n')
        staging.replace(state)
    (dest/'annual.csv').unlink(missing_ok=True)
