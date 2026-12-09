"""Verify and reconcile modeled settlement costs using published rate evidence."""

import json
from decimal import Decimal as D

from records import csv_text, fmt


AREAS = ('east', 'west')
SIDES = ('inc', 'dec')
EXECUTION_SCENARIOS = {
    'congestion_1': (1, 0),
    'congestion_2': (2, 0),
    'congestion_10': (10, 0),
    'congestion_and_area': (2, 1),
}
RECONCILIATION = ('date', 'rate_basis', 'market_availability', 'price_basis', 'placed_mw',
                  'previous_awarded_mw', 'awarded_mw', 'previous_gross_pnl', 'gross_pnl',
                  'previous_market_charges', 'market_charges', 'previous_impact',
                  'previous_pnl', 'pnl', 'pnl_change', 'previous_drawdown', 'revised_drawdown',
                  'settlement_proof_id')


def charges(rates, awards):
    if rates['kind'] == 'no_awards':
        if any(D(v) for v in awards.values()):
            raise ValueError('An awarded position requires a rate')
        return D(0)
    if rates['kind'] == 'proxy' and 'side_rates' in rates:
        return sum((D(q) * D(rates['side_rates'][key.split('_')[1]]) for key, q in awards.items()), D(0))
    if rates['kind'] not in ('published', 'proxy'):
        raise ValueError('Unknown rate basis')
    common = D(rates['rnu']) + D(rates['administration'])
    return sum((D(q) * (D(rates['make_whole'][key]) + common)
                for key, q in awards.items() if D(q)), D(0))


def verify_financials(values, rates):
    awards = values['awards']
    if set(awards) != {f'{area}_{side}' for area in AREAS for side in SIDES}:
        raise ValueError('Award geography schema')
    if any(not D(q).is_finite() or D(q) < 0 for q in awards.values()):
        raise ValueError('Invalid award quantities')
    quantity = sum(map(D, awards.values()))
    if fmt(quantity) != values['awarded_mw']:
        raise ValueError('Award geography does not reconcile')
    if abs(charges(rates, awards) - D(values['market_charges'])) > D('.000001'):
        raise ValueError('Settlement charge does not reconcile')
    if set(values) != {'awards', 'awarded_mw', 'gross_pnl', 'market_charges', 'pnl'}:
        raise ValueError('Settlement result fields')
    if abs(D(values['gross_pnl']) - D(values['market_charges']) - D(values['pnl'])) > D('.000002'):
        raise ValueError('Settlement components do not reconcile')


def read_settlement(root, day):
    path = root / 'proof/core/settlements' / f'{day}.json'
    return json.loads(path.read_bytes())['settlement_adjustment']


def reconciliation(root, rows):
    result = []
    old_equity = old_peak = new_equity = new_peak = D(0)
    for row in rows:
        if row['status'] != 'settled':
            continue
        adj = read_settlement(root, row['date'])
        old = adj['previous']
        new = adj['revised']
        old_equity += D(old['pnl'])
        new_equity += D(new['pnl'])
        old_peak = max(old_peak, old_equity)
        new_peak = max(new_peak, new_equity)
        result.append(dict(
            date=row['date'], rate_basis=adj['rates']['kind'],
            market_availability=adj['market']['status'], placed_mw=row['placed_mw'],
            price_basis=('refreshed_replay_prices' if adj['refreshed_price_source_sha256'] else 'archived_prices'),
            **{f'previous_{key}': old[key] for key in
               ('awarded_mw', 'gross_pnl', 'market_charges', 'impact', 'pnl')},
            **{key: new[key] for key in ('awarded_mw', 'gross_pnl', 'market_charges', 'pnl')},
            pnl_change=fmt(D(new['pnl']) - D(old['pnl'])),
            previous_drawdown=fmt(old_equity - old_peak),
            revised_drawdown=fmt(new_equity - new_peak),
            settlement_proof_id=row['settlement_proof_id'],
        ))
    return csv_text(RECONCILIATION, result)
