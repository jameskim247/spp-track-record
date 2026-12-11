"""Validate the Core CSVs, dated evidence, and file manifest."""

import json
import re
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from records import (DAILY, DAILY_VALUES, LIVE_START, PERIOD, ROOT, SERIES, STATUSES,
                     SUMMARY, aggregates, basis_for, csv_text, daily_rows, fill_rate,
                     json_bytes, private_state, proved, publication, read, read_record, sha256)
from risk import risk_files
from settlement import EXECUTION_SCENARIOS, reconciliation, verify_financials

CT = ZoneInfo('America/Chicago')
HASH = re.compile('[0-9a-f]{64}')


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def manifest_paths(root):
    def order(path):
        return path.relative_to(root).parts

    return [root/'README.md',
            *sorted((p for p in (root/'data').rglob('*') if p.is_file()), key=order),
            *sorted((p for p in (root/'proof/core').rglob('*') if p.is_file()), key=order)]


def manifest_text(root):
    return ''.join(f'{sha256(p.read_bytes())}  {p.relative_to(root).as_posix()}\n'
                   for p in manifest_paths(root))


def verify_evidence(root, row, day, signal):
    ds = row['date']
    settled = row['status'] == 'settled'
    evidence = root/'proof/core'
    commit_path = evidence/'commitments'/f'{ds}.json'
    settlement_path = evidence/'settlements'/f'{ds}.json'
    has_commit = day >= LIVE_START and (settled or row['status'] == 'pending_settlement')
    require(commit_path.is_file() == has_commit, ds+' commitment coverage')
    require(settlement_path.is_file() == bool(row['settlement_proof_id']), ds+' settlement receipt coverage')
    require(bool(row['settlement_proof_id']) == settled, ds+' settlement proof coverage')
    expected = {k: row[k] for k in ('date', 'signal_date', 'pnl', 'gross_pnl', 'placed_mw', 'awarded_mw')}
    if settled:
        body = settlement_path.read_bytes()
        require(sha256(body) == row['settlement_proof_id'], ds+' settlement receipt digest')
        receipt = json.loads(body)
        adjustment = receipt.get('settlement_adjustment')
        require(isinstance(adjustment, dict), ds+' settlement adjustment')
        expected['settlement_adjustment'] = adjustment
        verify_adjustment(ds, row, adjustment)
        expected['source_settlement_sha256'] = receipt.get('source_settlement_sha256')
        require(bool(HASH.fullmatch(expected['source_settlement_sha256'] or '')), ds+' settlement source digest')
    if day < LIVE_START:
        expected.update(source_kind=basis_for(ds), source_orders_sha256=receipt.get('source_orders_sha256'))
        require(receipt == expected and HASH.fullmatch(expected['source_orders_sha256'] or ''),
                ds+' retrospective receipt fields')
        return [settlement_path]
    if not has_commit:
        return []
    commit = json.loads(commit_path.read_bytes())
    require(set(commit) == {'date', 'signal_date', 'sealed_utc', 'commitment_sha256'}, ds+' commitment schema')
    require(commit['date'] == ds and commit['signal_date'] == row['signal_date']
            and HASH.fullmatch(commit['commitment_sha256']), ds+' commitment binding')
    stamp = datetime.fromisoformat(commit['sealed_utc'])
    require(stamp.utcoffset() == timedelta(0)
            and stamp < datetime.combine(signal, time(9, 30), CT), ds+' seal deadline')
    if not settled:
        return [commit_path]
    expected['commitment_sha256'] = commit['commitment_sha256']
    require(receipt == expected, ds+' settlement receipt fields')
    return [commit_path, settlement_path]


def verify_adjustment(day, row, adjustment):
    rates, market, previous, revised = (adjustment[k] for k in ('rates', 'market', 'previous', 'revised'))
    require(all(revised[k] == row[k] for k in ('awarded_mw', 'gross_pnl', 'pnl')), day+' revised receipt values')
    verify_financials(revised, rates)
    require(Decimal(previous['awarded_mw']) <= Decimal(row['placed_mw']), day+' previous award bounds')
    require(abs(Decimal(previous['gross_pnl']) - Decimal(previous['market_charges'])
                - Decimal(previous['impact']) - Decimal(previous['pnl'])) <= Decimal('.000002'), day+' previous receipt values')
    require(market['status'] in ('available', 'unavailable', 'unverified'), day+' eligibility status')
    if market['status'] != 'unverified':
        require(HASH.fullmatch(market['source_sha256']), day+' market availability source')
    require(bool(market['unavailable_areas']) == (market['status'] == 'unavailable'), day+' area eligibility')
    refreshed = adjustment['refreshed_price_source_sha256']
    loc = adjustment.get('location_eligibility')
    if loc:
        require(HASH.fullmatch(loc['model_sha256']) and int(loc['excluded_orders']) > 0, day+' location evidence')
        require(loc['treatment'] == ('sealed_model' if day >= '2026-12-12' else 'dated_nonbid'), day+' location treatment')
        before, removed = loc['before'], loc['excluded']
        for part in (before, removed):
            verify_financials(part, rates)
        require(0 <= Decimal(removed['awarded_mw']) <= Decimal(loc['excluded_submitted_mwh']) <= Decimal(row['placed_mw']), day+' excluded quantities')
        for key in ('awarded_mw','gross_pnl','market_charges','pnl'):
            require(abs(Decimal(before[key])-Decimal(removed[key])-Decimal(revised[key])) <= Decimal('.005'), day+' eligibility reconciliation '+key)
        for key in before['awards']:
            require(Decimal(before['awards'][key])-Decimal(removed['awards'][key]) == Decimal(revised['awards'][key]),day+' excluded area and side')
        if not refreshed and not market['unavailable_areas']:
            basis = revised if loc['treatment'] == 'sealed_model' else before
            require(abs(Decimal(basis['gross_pnl'])-Decimal(previous['gross_pnl'])) <= Decimal('.05')
                    and Decimal(basis['awarded_mw']) == Decimal(previous['awarded_mw']), day+' archived awards')
    if refreshed:
        require(basis_for(day) == 'historical_replay' and HASH.fullmatch(refreshed), day+' revised price evidence')
    elif not loc and not market['unavailable_areas']:
        require(previous['gross_pnl'] == revised['gross_pnl'], day+' undocumented gross revision')
    if day >= '2026-04-01' and Decimal(revised['awarded_mw']):
        require(HASH.fullmatch(adjustment['geography_sha256'] or ''), day+' BAA source')
    if rates['kind'] == 'published':
        for kind in ('mwp', 'neutrality'):
            ref = rates[kind]
            require(HASH.fullmatch(ref['sha256']) and ref['run_type'] and ref['filename']
                    and ref['posted'] >= day, day+' settlement workbook provenance')
    else:
        require(rates['kind'] == 'proxy' and rates['method'], day+' proxy provenance')
        if 'component_sources' in rates:
            require(bool(rates['administration_source']), day+' applicable administration fee')
            for component in rates['component_sources'].values():
                if component['kind'] == 'published':
                    require(HASH.fullmatch(component['workbook']['sha256']), day+' component workbook evidence')
                else:
                    require(0 < component['observations'] <= 28
                            and component['first_day'] <= component['last_day'] < day
                            and all(HASH.fullmatch(ref['sha256']) for ref in component['workbooks']),
                            day+' component proxy coverage')
        else:
            require(bool(rates['source_month']), day+' archived monthly fallback')
    require(set(adjustment['execution']) == (EXECUTION_SCENARIOS.keys() if day <= '2026-10-31' else set()),
            day+' execution coverage')
    for values in [revised, *adjustment['execution'].values()]:
        verify_financials(values, rates)
        require(Decimal(values['awarded_mw']) <= Decimal(row['placed_mw']), day+' modeled award bounds')
        for area in market['unavailable_areas']:
            require(not any(Decimal(q) for k, q in values['awards'].items() if k.startswith(area+'_')),
                    day+' awards in unavailable area')
    if day == '2024-08-10':
        require(market['notice'] and all(Decimal(row[k]) == 0 for k in ('pnl', 'gross_pnl', 'awarded_mw', 'fill_rate'))
                and Decimal(row['placed_mw']) == Decimal('1205'), day+' documented outage correction')


def validate(root, rows):
    require(rows and rows[0]['date'] == '2022-01-01', 'historical start date')
    require(list(daily_rows(rows)) == rows, 'daily curve or row hash')
    expected_proofs = set()
    previous = None
    for row in rows:
        ds = row['date']
        day = date.fromisoformat(ds)
        signal = day - timedelta(days=1)
        basis = basis_for(ds)
        status = row['status']
        require(day.isoformat() == ds and row['signal_date'] == signal.isoformat(), ds+' dates')
        if previous is not None:
            require(day == previous + timedelta(days=1)
                    or (previous == date(2026, 12, 3) and day == LIVE_START), ds+' calendar gap')
        previous = day
        public_unknown = status == 'unknown_decision' and private_state() is None
        require((status in STATUSES or public_unknown) and (basis == 'forward_paper' or status == 'settled'), ds+' status')
        for field in DAILY_VALUES:
            require(row[field] == '' or Decimal(row[field]).is_finite(), ds+' '+field)
        placed, awarded = row['placed_mw'], row['awarded_mw']
        require(placed == '' or Decimal(placed) >= 0, ds+' placed volume')
        if status == 'settled':
            require(row['pnl'] != '' and row['gross_pnl'] != '' and awarded != ''
                    and Decimal(awarded) >= 0, ds+' settlement values')
            require(placed != '' and Decimal(awarded) <= Decimal(placed), ds+' award exceeds submission or no submitted volume')
        else:
            require(row['pnl'] == row['gross_pnl'] == awarded == '', ds+' unresolved values')
            require(status == 'pending_settlement' or placed == '', ds+' unverified submissions')
        require(row['fill_rate'] == fill_rate(placed, awarded), ds+' fill rate')
        expected_proofs.update(verify_evidence(root, row, day, signal))
    actual_proofs = {p for p in (root/'proof/core').rglob('*') if p.is_file()}
    require(actual_proofs == expected_proofs, 'dated proof file set')


def verify(root=ROOT):
    dest = root/'data'/SERIES
    priced = read(dest/'daily.csv')
    require(bool(priced) and tuple(priced[0]) == DAILY and all(r['status']=='settled' for r in priced), 'daily schema')
    rows = read_record(root)
    require([r for r in rows if r['status']=='settled']==priced, 'settled CSV order and coverage')
    validate(root, rows)
    report_rows = [r for r in rows if r['date'] <= priced[-1]['date']]
    for interval, fields in (('weekly', PERIOD), ('monthly', PERIOD), ('summary', SUMMARY)):
        path = dest/(interval+'.csv')
        expected = list(aggregates(report_rows, interval))
        if any(r['status'] == 'unknown_decision' for r in report_rows):
            actual = read(path)
            require(len(actual) == len(expected), interval+' length')
            for i, (target, item) in enumerate(zip(expected, actual)):
                start = target.get('period_start', target.get('start_date'))
                end = target.get('period_end', target.get('end_date'))
                unknown = sum(r['status'] == 'unknown_decision' and start <= r['date'] <= end
                              for r in report_rows)
                if unknown:
                    counts = [int(item[key]) for key in ('missing_days', 'unverified_days')]
                    require(min(counts) >= 0 and sum(counts) == unknown, interval+' unresolved counts')
                    values = {k: v for k, v in target.items() if k != 'proof_id'}
                    values.update(missing_days=counts[0], unverified_days=counts[1])
                    expected[i] = proved(values)
        require(path.read_text(encoding='utf-8') == csv_text(fields, expected), interval)
    require({p.name for p in dest.iterdir()} ==
            {'daily.csv', 'weekly.csv', 'monthly.csv', 'summary.csv', 'reconciliation.csv'}, 'Core file set')
    state = private_state()
    if state is not None:
        require(state.read_bytes() == json_bytes(publication(rows))+b'\n', 'private publication metadata')
    risk = root/'data/risk'
    require((dest/'reconciliation.csv').read_text(encoding='utf-8') == reconciliation(root, rows), 'settlement reconciliation')
    for filename, content in risk_files(rows, root).items():
        require((risk/filename).read_bytes() == content.encode('utf-8'), 'risk calculations '+filename)
    require({p.name for p in (root/'data').iterdir()} == {SERIES, 'docs', 'risk'}, 'portfolio scope')
    require((root/'proof/records.sha256').read_text(encoding='ascii') == manifest_text(root), 'file manifest')
    print('Verified Core dates, row hashes, settlement receipts, financial rollups, risk and file digests.')


if __name__ == '__main__':
    verify()
