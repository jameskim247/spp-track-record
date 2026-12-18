"""Verify one aggregate record, its derived tables and its file manifest. Standard library only."""
import csv,datetime as dt,hashlib,json,math,re,statistics,sys
from decimal import Decimal as D,ROUND_HALF_UP
from pathlib import Path
from itertools import groupby
from zoneinfo import ZoneInfo
from xml.etree import ElementTree

root=Path(__file__).resolve().parents[1]
manifest='proof/records.sha256'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def rows(name):
    with (root/f'data/core/{name}.csv').open(encoding='utf8',newline='') as f:
        data=csv.DictReader(f,strict=True)
        require(data.fieldnames and len(set(data.fieldnames))==len(data.fieldnames),'schema '+name)
        out=list(data)
        require(out and all(None not in r and None not in r.values() for r in out),'fields '+name)
        if 'id' in out[0]:
            require(len({r['id'] for r in out if re.fullmatch('[0-9a-f]{16}',r['id'])})==len(out),'duplicate identifier')
        return out
def content():
    entries=[]
    for top in root.iterdir():
        if top.name=='.git':continue
        for p in ([top] if top.is_file() else top.rglob('*')):
            require(not p.is_symlink(),'symlink')
            if not p.is_file() or '__pycache__' in p.parts:continue
            name=p.relative_to(root).as_posix()
            if name!=manifest:entries.append((name,sha(p.read_bytes())))
    return ''.join(f'{digest}  {name}\n' for name,digest in sorted(entries)).encode()
def drawdown(xs):
    total=high=low=D(0)
    for x in xs:
        total+=x
        high=max(high,total)
        low=min(low,total-high)
    return low
def ratio(xs):
    sd=statistics.stdev(xs) if len(xs)>1 else None
    return round(float(statistics.mean(xs)/sd)*math.sqrt(365),6) if sd else None
def compare_ratio(s,v):require((float(s) if s else None)==v,'Sharpe')
def num(s):
    n=D(s)
    require(n.is_finite(),'nonfinite')
    return n
def groups(daily,name):
    def key(r):
        d=dt.date.fromisoformat(r['date'])
        return d.isocalendar()[:2] if name=='weekly' else (d.year,d.month) if name=='monthly' else d.year
    for _,g in groupby(daily,key):yield list(g)
def window(a,g):
    require((a.get('period_start',a.get('start_date')),a.get('period_end',a.get('end_date')),int(a['calendar_days']))==(g[0]['date'],g[-1]['date'],len(g)),'period coverage')
    return [num(r['pnl']) for r in g if r['pnl']],sum(r['status']=='provisional' for r in g)
def rollups(daily,spp):
    for name in ['weekly','monthly','summary']:
        for a,g in zip(rows(name),groups(daily,name),strict=True):
            v,n=window(a,g)
            if spp:
                settlement_period(a,g,v,n)
                continue
            require(int(a['reported_days'])==len(v),'priced dates')
            if v:
                state=('provisional' if n else 'reported') if len(v)==len(g) else ('partial_provisional' if n else 'partial')
                require(a['status']==state and (num(a['pnl']),num(a['worst_day']),num(a['max_drawdown']))==(sum(v),min(v),drawdown(v)),'aggregate '+name)
            else:require({a['status']}=={r['status'] for r in g} and not any(a[k] for k in ('pnl','worst_day','max_drawdown')),'empty period')
def accounts(detail,annual):
    for a,g in zip(annual,groups(detail,'summary'),strict=True):
        v,n=window(a,g)
        y=int(a['year'])
        require(a['year']==g[0]['date'][:4] and a['currency']=='USD' and (int(a['days']),int(a['provisional_days']))==(len(v),n),'annual coverage')
        if not v:
            require(a['status']=='unavailable' and not any(a[k] for k in ('pnl','roc','sharpe','max_drawdown','required_capital','classification','as_of')),'unpriced account')
            continue
        priced=[r for r in g if r['pnl']]
        require(a['as_of']==priced[-1]['date'] and a['classification']=='+'.join(sorted({r['classification'] for r in priced})),'annual basis')
        require(num(a['pnl'])==sum(v) and num(a['max_drawdown'])==drawdown(v),'annual results')
        compare_ratio(a['sharpe'],ratio(v))
        if a['status']=='funding_pending':
            require(a['as_of']>='2026-12-09' and not a['required_capital'] and not a['roc'],'pending funding')
            continue
        capital,roc=num(a['required_capital']),num(a['roc'])
        require(capital>0 and capital+D('.005')>=2*abs(drawdown(v)),'loss reserve')
        interest=capital*roc-sum(v)
        eps=D('.01')*(1+abs(roc))+capital*D('1e-10')
        bound=D('.04')*(capital+sum(max(0,x) for x in v))*len(v)/(dt.date(y+1,1,1)-dt.date(y,1,1)).days
        require(-eps<=interest<=bound+eps,'interest bound')
def documents(annual):
    docs=root/'data/docs'
    pdf,=docs.glob('*.pdf')
    overview,=docs.glob('*overview.md')
    require(pdf.read_bytes().startswith(b'%PDF-'),'PDF')
    ElementTree.parse(docs/'assets/performance.svg')
    for p in (root/'README.md',overview):
        text=p.read_text(encoding='utf8')
        require('Required capital' in text and 'ROC' in text and '4%' in text,'funding disclosure')
        for a in annual:
            if not a['days'] or not int(a['days']):continue
            line,=[s for s in text.splitlines() if s.startswith('| '+a['year']+' ')]
            if a['status']=='funding_pending':
                require(format(num(a['pnl']),',.2f') in line and line.endswith('| — | — |'),'funding cells')
                continue
            for token in (f"{num(a['pnl']):,.2f}",f"{num(a['required_capital']):,.2f}",f"{num(a['roc']):.2%}"):
                require(token in line,'document value '+a['year'])
        for name in re.findall(r'\]\(([^)]+)\)',text):
            dest=(p.parent/name).resolve()
            require(dest.is_relative_to(root) and dest.is_file(),'broken link')
def reconcile():
    require((root/manifest).read_bytes()==content(),'manifest mismatch')
    require({p.stem for p in root.rglob('*.csv') if '.git' not in p.parts}=={'daily','weekly','monthly','summary','performance','capital'},'table set')
    daily,detail,annual=map(rows,['daily','performance','capital'])
    require(len({(a['product'],a['edition']) for a in annual})==1 and re.fullmatch('[0-9a-f]{16}',annual[0]['edition']),'mixed edition')
    product=annual[0]['product']
    spp=product=='SPP'
    start=dt.date(2022 if spp else 2023,1,1)
    end=max(a['date'] for a in daily if a['pnl'])
    total=high=D(0)
    history=[]
    for i,(a,b) in enumerate(zip(daily,detail,strict=True)):
        ds=a['date']
        require(ds==str(start+dt.timedelta(days=i)) and all(a[k]==b[k] for k in ('date','pnl','cumulative_pnl','status')),'daily coverage')
        require(a['pnl_drawdown' if spp else 'drawdown']==b['drawdown'],'daily drawdown')
        if not a['pnl']:
            require(not any(b[k] for k in ('cumulative_pnl','drawdown','rolling_sharpe_30')) and ((ds>end and a['status'] in ('pending','awaiting_final','awaiting_rates')) or (product=='CAISO' and ds[:4]=='2023' and a['status']=='recovery_pending')),'gap '+ds)
            continue
        require(a['status'] in ('provisional','settled' if spp else 'reported'),'daily status')
        if spp and ds=='2026-12-06':total=high=D(0)
        x=num(a['pnl'])
        if product=='CAISO' and ds=='2026-07-29':require(x==0 and b['classification']=='auction_suspended','suspended auction')
        total+=x
        high=max(total,high)
        require(num(a['cumulative_pnl'])==total and num(b['drawdown'])==total-high,'running result')
        history.append(float(x))
        compare_ratio(b['rolling_sharpe_30'],ratio(history[-30:]) if len(history)>=30 else None)
    if spp:receipts(daily)
    rollups(daily,spp)
    accounts(detail,annual)
    documents(annual)
    return annual
def validate():
    annual=reconcile()
    for a in annual:
        if int(a['days']):
            require(a['status']=='funding_pending' or a['status']==('provisional' if int(a['provisional_days']) else 'reported'),'unverified period')
            require(set(a['classification'].split('+'))<={'retrospective','forward_paper','auction_suspended','rehearsal'},'unverified basis')
    for p in [root/'README.md',*list((root/'data/docs').rglob('*.md')),*list((root/'data/docs').rglob('*.svg'))]:
        require(not re.search('private review|unverified|funding inputs require verification',p.read_text(encoding='utf8'),re.I),'private document')
    if '--require-current' in sys.argv:
        require(dt.date.fromisoformat(annual[-1]['as_of'])>=dt.datetime.now(ZoneInfo('America/Los_Angeles')).date()-dt.timedelta(days=3),'stale record')
    print('Verified aggregate record')

"""SPP evidence rules. Concatenated with the aggregate verifier at build time."""
from decimal import Decimal
HASH=re.compile('[0-9a-f]{64}')
AREAS=('east','west')
SIDES=('inc','dec')
EXECUTION_SCENARIOS=dict.fromkeys(['congestion_1','congestion_2','congestion_10','congestion_and_area'])
def basis_for(ds):return 'backtest' if ds<'2026-11-01' else 'historical_replay' if ds<'2026-12-06' else 'forward_paper'
def fmt(n,places=6):return format(n.quantize(D(1).scaleb(-places),rounding=ROUND_HALF_UP),'f')
def proof_id(a):return sha(json.dumps({k:v for k,v in a.items() if k!='proof_id'},sort_keys=True,separators=(',',':')).encode())
def quantity(a,placed,award):
    require(0<=award<=placed and num(a['placed_mw'])==placed and num(a['awarded_mw'])==award and a['fill_rate']==fmt(award/placed if placed else D(0),8),'quantities')
def settlement_period(a,g,v,n):
    require(len(g)==len(v) and proof_id(a)==a['proof_id'],'rollup proof')
    require(int(a['provisional_days'])==n and int(a['settled_days'])==len(g)-n and a['status']==('provisional' if n else 'settled'),'rate status')
    require(all(int(a[k])==0 for k in ['pending_days','missing_days','unverified_days','out_of_record_days']),'settlement coverage')
    quantity(a,sum(num(r['placed_mw']) for r in g),sum(num(r['awarded_mw']) for r in g))
    require(a.get('pnl',a.get('total_pnl'))==fmt(sum(v),2) and a['mean_day_pnl']==fmt(sum(v)/len(v)) and a['worst_day_pnl']==fmt(min(v),2),'settlement totals')
    if 'total_pnl' in a:
        require(a['year']==g[0]['date'][:4] and a['gross_pnl']==fmt(sum(num(r['gross_pnl']) for r in g),2),'gross')
        require(a['max_pnl_drawdown']==fmt(drawdown(v),2) and a['annualized_pnl']==fmt(365*sum(v)/len(v),2),'risk')
        compare_ratio(a['annualized_pnl_mean_to_stdev'],ratio(v))
        require(a['latest_settled_date']==max((r['date'] for r in g if r['status']=='settled'),default=''),'last settlement')
def estimated(rates,awards):
    used={k for k,q in awards.items() if num(q)>0}
    if not used:return False
    parts=rates.get('component_sources')
    if not parts:return rates['kind']=='proxy'
    return any(parts[k]['kind']!='published' for k in used|{'rnu'})
def receipts(daily):
    evidence=root/'proof/core'
    commits={}
    for p in sorted((evidence/'commitments').glob('*.json')):
        r=json.loads(p.read_bytes())
        d=dt.date(2026,12,6)+dt.timedelta(days=len(commits))
        signal=d-dt.timedelta(days=1)
        require(set(r)=={'date','signal_date','sealed_utc','commitment_sha256'} and p.stem==r['date']==str(d) and r['signal_date']==str(signal) and HASH.fullmatch(r['commitment_sha256']),'commitment')
        t=dt.datetime.fromisoformat(r['sealed_utc'].replace('Z','+00:00'))
        require(t.utcoffset()==dt.timedelta(0) and t<dt.datetime.combine(signal,dt.time(9,30),ZoneInfo('America/Chicago')),'late seal')
        commits[p.stem]=r['commitment_sha256']
    require({p.stem for p in (evidence/'settlements').glob('*.json')}=={a['date'] for a in daily},'receipt coverage')
    for a in daily:
        ds=a['date']
        require(a['signal_date']==str(dt.date.fromisoformat(ds)-dt.timedelta(days=1)) and a['proof_id']==proof_id(a),'row proof '+ds)
        quantity(a,num(a['placed_mw']),num(a['awarded_mw']))
        raw=(evidence/'settlements'/(ds+'.json')).read_bytes()
        require(sha(raw)==a['settlement_proof_id'],'receipt digest '+ds)
        r=json.loads(raw)
        expected={k:a[k] for k in ('date','signal_date','pnl','gross_pnl','placed_mw','awarded_mw')}
        if ds<'2026-12-06':
            expected.update(source_kind=basis_for(ds),source_orders_sha256=r['source_orders_sha256'])
            require(HASH.fullmatch(r['source_orders_sha256']),'order hash')
        else:expected['commitment_sha256']=commits[ds]
        adj=r['settlement_adjustment']
        expected.update(settlement_adjustment=adj,source_settlement_sha256=r['source_settlement_sha256'])
        require(HASH.fullmatch(r['source_settlement_sha256']),'source digest')
        rates=adj['rates']
        require(a['status']==('provisional' if estimated(rates,adj['revised']['awards']) else 'settled'),'rate basis '+ds)
        if 'source_receipt' in r:
            expected['source_receipt']=r['source_receipt']
            require(HASH.fullmatch(r['source_receipt']) and set(adj)=={'rates','revised'} and rates['kind']=='published','source revision')
            for k in ('mwp','neutrality'):
                ref=rates[k]
                require(HASH.fullmatch(ref['sha256']) and ref['run_type'] and ref['filename'] and ref['posted']>=ds,'workbook')
            verify_financials(adj['revised'],rates)
            require(all(adj['revised'][k]==a[k] for k in ('gross_pnl','pnl','awarded_mw')),'revised values')
        else:verify_adjustment(ds,a,adj)
        require(expected==r,'receipt fields '+ds)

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



if __name__=='__main__':validate()
