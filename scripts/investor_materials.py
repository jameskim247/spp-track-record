"""Build the dated, self-contained three-page SPP investor brief.

Run explicitly from the repository root: python scripts/investor_materials.py
Requires matplotlib and reportlab. Routine paper publication does not call this
builder. The reviewed overview is editorial source; its figures must be reviewed
when selecting a new source commit. Inputs come from the repository and are
checked against pinned Git blob hashes; Git history supplies older inputs when
the current ledger has advanced. The chart is rendered in a temporary directory
and embedded in the PDF. No standalone assets or copied source files are written.
"""

from __future__ import annotations

import calendar
import csv
import hashlib
import io
import json
import subprocess
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'data/docs'
SOURCE_COMMIT = 'bbd15f1b929ed94cfe06d6da4f8b75fc25959e61'
PREPARED_DATE = '2026-12-09'
SOURCE_FILES = {
    'data/core/daily.csv': 'cebda357accd9c2f4b90216e75b22aed191b5336',
    'data/core/publication.json': '7dc1a11b6fb6143050df67c78f080e01affd94cc',
    'data/core/reconciliation.csv': 'a1e9438e5c653fa5de10bbbbd3a6b31b2e1abaaa',
    'data/risk/stress.csv': '8a68da92ea7db753ea139707b0b4a911b851fcf6',
}
START = '2023-01-01'
NAVY = '#173548'
TEAL = '#008994'
MUTED = '#59738A'
PALE = '#EDF4F7'
GRID = '#CCDDE6'
RED = '#C84F56'
AMBER = '#B67C24'
BLUE = '#456DA7'


def number(value, places=0):
    q = Decimal(1).scaleb(-places)
    return f'{Decimal(value).quantize(q, rounding=ROUND_HALF_UP):,.{places}f}'


def money(value, places=0):
    v = Decimal(value)
    return ('-$' if v < 0 else '$') + number(abs(v), places)


def short_date(value):
    day = date.fromisoformat(value)
    return f'{day.day} {calendar.month_abbr[day.month]}'


def source_text(relative_path):
    expected = SOURCE_FILES[relative_path]

    def digest(data):
        return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()

    path = ROOT / relative_path
    data = path.read_bytes() if path.is_file() else b''
    if digest(data) != expected:
        try:
            result = subprocess.run(['git', 'show', f'{SOURCE_COMMIT}:{relative_path}'],
                                    cwd=ROOT, check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError) as error:
            raise RuntimeError(f'Pinned input unavailable: {relative_path} at {SOURCE_COMMIT}. '
                               'Fetch that source commit or restore the matching input before rebuilding.') from error
        data = result.stdout
    if digest(data) != expected:
        raise ValueError(f'Source hash mismatch: {relative_path}')
    return data.decode('utf-8')


def read_csv(relative_path):
    return list(csv.DictReader(io.StringIO(source_text(relative_path))))


def add(rows, field='pnl'):
    return sum((Decimal(row[field]) for row in rows), Decimal(0))


def common_window_sharpe(rows):
    """Annualized daily dollar-P&L Sharpe for the fixed comparison window."""
    start, end = '2024-01-01', '2026-11-30'
    part = [r for r in rows if start <= r['date'] <= end and r['status'] == 'settled']
    expected = (date.fromisoformat(end) - date.fromisoformat(start)).days + 1
    assert len(part) == expected and len({r['date'] for r in part}) == expected, 'Sharpe window coverage'
    values = [Decimal(r['pnl']) for r in part]
    mean = sum(values) / len(values)
    sample_sd = (sum((value - mean) ** 2 for value in values) / (len(values) - 1)).sqrt()
    return dict(start=start, end=end, observations=len(values),
                value=str(mean / sample_sd * Decimal(365).sqrt()))


def basis(ds):
    if ds <= '2026-10-31':
        return 'backtest'
    if ds <= '2026-12-03':
        return 'historical_replay'
    if ds >= '2026-12-06':
        return 'forward_paper'
    return 'out_of_record'


def statistics(rows, rate=Decimal(0)):
    values = [Decimal(r['pnl']) - rate * Decimal(r['awarded_mw']) for r in rows]
    equity = peak = worst = Decimal(0)
    peak_date = worst_peak = trough = None
    worst_peak_equity = Decimal(0)
    path = []
    months = defaultdict(list)
    for row, value in zip(rows, values):
        equity += value
        if equity > peak:
            peak, peak_date = equity, row['date']
        if equity - peak < worst:
            worst = equity - peak
            worst_peak, trough, worst_peak_equity = peak_date, row['date'], peak
        path.append((row['date'], equity))
        months[row['date'][:7]].append((row['date'], value))
    complete = {k: v for k, v in months.items()
                if len(v) == calendar.monthrange(int(k[:4]), int(k[5:]))[1]}
    return dict(total=str(sum(values)), max_drawdown=str(abs(worst)),
                drawdown_peak=worst_peak, drawdown_trough=trough,
                drawdown_recovery=next((day for day, value in path
                                       if trough and day > trough and value >= worst_peak_equity), None),
                positive_days=sum(v > 0 for v in values),
                complete_months=len(complete),
                positive_complete_months=sum(sum(v for _, v in entries) > 0
                                             for entries in complete.values()))


def load_inputs():
    meta = dict(source_commit=SOURCE_COMMIT)
    all_rows = read_csv('data/core/daily.csv')
    rows = [r for r in all_rows if r['date'] >= START and r['status'] == 'settled']
    publication = json.loads(source_text('data/core/publication.json'))
    assert publication['pnl_basis'] == 'after_modeled_spp_settlement_charges'
    risk = read_csv('data/risk/stress.csv')
    return meta, all_rows, rows, publication, risk


def build_exhibits(meta, rows, publication):
    base = statistics(rows)
    gross = add(rows, 'gross_pnl')
    net = add(rows)
    reconciliation = {r['date']: r for r in read_csv('data/core/reconciliation.csv')}
    reconciled = [reconciliation[r['date']] for r in rows]
    for row, entry in zip(rows, reconciled):
        for key in ('pnl', 'gross_pnl', 'placed_mw', 'awarded_mw'):
            assert Decimal(row[key]) == Decimal(entry[key]), (row['date'], key)
        residual = Decimal(entry['gross_pnl']) - Decimal(entry['market_charges']) - Decimal(entry['pnl'])
        assert abs(residual) <= Decimal('0.000002'), row['date']
    market_charges = add(reconciled, 'market_charges')
    assert abs(gross - market_charges - net) <= Decimal('0.000002')
    years = {}
    for year in sorted({r['date'][:4] for r in rows}):
        part = [r for r in rows if r['date'][:4] == year]
        costs = [reconciliation[r['date']] for r in part]
        years[year] = dict(days=len(part), gross=str(add(part, 'gross_pnl')),
                           deductions=str(add(part, 'gross_pnl') - add(part)), net=str(add(part)),
                           transaction_fees=str(add(costs, 'market_charges')))
    cohorts = {}
    for name in ('backtest', 'historical_replay', 'forward_paper'):
        part = [r for r in rows if basis(r['date']) == name]
        cohorts[name] = dict(days=len(part), start=part[0]['date'], end=part[-1]['date'],
                             net=str(add(part)), gross=str(add(part, 'gross_pnl')))
    rates = ('0', '0.25', '0.50', '1.00')
    sensitivities = {s: statistics(rows, Decimal(s)) for s in rates}
    volumes = {key: dict(total=str(add(rows, key)),
                        median=str(median(Decimal(r[key]) for r in rows)),
                        maximum=str(max(Decimal(r[key]) for r in rows)))
               for key in ('placed_mw', 'awarded_mw')}
    best = sorted(rows, key=lambda r: Decimal(r['pnl']), reverse=True)[:5]
    metrics = dict(source_commit=meta['source_commit'], start=rows[0]['date'], end=rows[-1]['date'],
                   priced_days=len(rows), calendar_days=(date.fromisoformat(rows[-1]['date']) - date.fromisoformat(START)).days + 1,
                   gross=str(gross), deductions=str(gross - net), net=str(net),
                   transaction_fees=str(market_charges), **base,
                   common_sharpe=common_window_sharpe(rows),
                   years=years, cohorts=cohorts, sensitivities=sensitivities, volumes=volumes,
                   top_five_pnl=str(add(best)), top_five_share=str(add(best) / net),
                   excluding_top_five=str(net - add(best)),
                   flagged_rate_dates=[r['date'] for r in reconciled if r['rate_basis'] == 'proxy'],
                   zero_award_unavailable_dates=[r['date'] for r in reconciled
                                                 if r['market_availability'] == 'unavailable' and Decimal(r['awarded_mw']) == 0],
                   pending=publication['unresolved_days'])
    last = max([rows[-1]['date']] + [r['date'] for r in publication['unresolved_days']])
    by_day = {r['date']: r for r in rows}
    pending = {r['date']: r for r in publication['unresolved_days']}
    fields = ('date', 'evidence_basis', 'record_status', 'gross_pnl', 'transaction_fees', 'rate_basis', 'modeled_deductions',
              'pnl', 'placed_mw', 'awarded_mw', 'observed_cumulative_pnl', 'observed_drawdown',
              'pnl_plus_0_25', 'pnl_plus_0_50', 'pnl_plus_1_00', 'source_proof_id')
    series = []
    equity = peak = Decimal(0)
    ds = date.fromisoformat(START)
    while ds <= date.fromisoformat(last):
        key = ds.isoformat()
        out = dict.fromkeys(fields, '')
        out.update(date=key, evidence_basis=basis(key))
        if key in by_day:
            r = by_day[key]
            equity += Decimal(r['pnl'])
            peak = max(peak, equity)
            out.update(record_status='settled', gross_pnl=r['gross_pnl'], pnl=r['pnl'],
                       transaction_fees=reconciliation[key]['market_charges'], rate_basis=reconciliation[key]['rate_basis'],
                       modeled_deductions=str(Decimal(r['gross_pnl']) - Decimal(r['pnl'])),
                       placed_mw=r['placed_mw'], awarded_mw=r['awarded_mw'],
                       observed_cumulative_pnl=str(equity), observed_drawdown=str(equity - peak),
                       source_proof_id=r['proof_id'])
            for rate, field in [('0.25', 'pnl_plus_0_25'), ('0.50', 'pnl_plus_0_50'), ('1.00', 'pnl_plus_1_00')]:
                out[field] = str(Decimal(r['pnl']) - Decimal(rate) * Decimal(r['awarded_mw']))
        elif key in pending:
            out.update(record_status='pending_settlement', placed_mw=pending[key]['placed_mw'])
        else:
            out.update(record_status='out_of_record')
        series.append(out)
        ds += timedelta(days=1)
    return metrics, series


def draw_chart(metrics, series, chart_path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8,
                         'text.color': NAVY, 'axes.labelcolor': MUTED,
                         'xtick.color': MUTED, 'ytick.color': MUTED})
    fig, (ax, dd) = plt.subplots(2, 1, figsize=(8.6, 3.2), sharex=True,
                                  gridspec_kw={'height_ratios': [2.05, 1], 'hspace': .30})
    dates = [date.fromisoformat(r['date']) for r in series]
    eq = [float(r['observed_cumulative_pnl']) if r['observed_cumulative_pnl'] else float('nan') for r in series]
    draw = [float(r['observed_drawdown']) if r['observed_drawdown'] else float('nan') for r in series]
    styles = [('backtest', TEAL, 'Backtest to 31 Oct 2026'),
              ('historical_replay', AMBER, 'Historical replay, 1 Nov-3 Dec'),
              ('forward_paper', BLUE, f"Forward paper, 6-{date.fromisoformat(metrics['end']).day} Dec")]
    for name, color, label in styles:
        yy = [v if r['evidence_basis'] == name else float('nan') for r, v in zip(series, eq)]
        ax.plot(dates, yy, color=color, lw=1.5, label=label, marker='o' if name == 'forward_paper' else None,
                markersize=3, zorder=3)
    ax.set_title('Cumulative P&L after transaction fees', loc='left', fontsize=10, fontweight='bold', pad=22)
    ax.legend(loc='lower left', bbox_to_anchor=(0, 1.005), ncol=3, frameon=False, fontsize=7.1,
              handlelength=1.8, columnspacing=1.5, borderaxespad=0)
    ax.set_yticks([0, 2_000_000, 4_000_000, 6_000_000])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: '$0' if x == 0 else f'${x/1e6:.0f}m'))
    ax.set_ylim(-150000, 6100000)
    ax.annotate(f"${float(metrics['net'])/1e6:.2f}m", (date.fromisoformat(metrics['end']), float(metrics['net'])),
                xytext=(-2, 6), textcoords='offset points', ha='right', color=TEAL, fontweight='bold', fontsize=9)
    dd.plot(dates, draw, color=RED, lw=.65)
    dd.fill_between(dates, draw, 0, color=RED, alpha=.06)
    dd.set_title('Drawdown of the same observed dollar P&L', loc='left', fontsize=8, color=RED, pad=3)
    dd.set_yticks([0, -150000, -300000])
    dd.yaxis.set_major_formatter(FuncFormatter(lambda x, _: '$0' if x == 0 else f'-${abs(x)/1000:.0f}k'))
    dd.set_ylim(-float(metrics['max_drawdown']) * 1.15, 10000)
    dd.annotate('Maximum: ' + money(metrics['max_drawdown']),
                (date.fromisoformat(metrics['end']), -float(metrics['max_drawdown']) * .93), ha='right', color=RED, fontsize=7.5,
                bbox=dict(facecolor='white', edgecolor='none', pad=1.0))
    ticks = [date(2023, 1, 1), date(2024, 1, 1), date(2025, 1, 1), date(2026, 1, 1), date.fromisoformat(metrics['end'])]
    dd.set_xticks(ticks)
    dd.set_xticklabels(['Jan 2023', 'Jan 2024', 'Jan 2025', 'Jan 2026', f"{short_date(metrics['end'])} {metrics['end'][:4]}"])
    for axis in (ax, dd):
        axis.grid(axis='y', color=GRID, linewidth=.5)
        axis.set_axisbelow(True)
        axis.spines[['top', 'right', 'left']].set_visible(False)
        axis.spines['bottom'].set_color(GRID)
        axis.tick_params(axis='both', length=0, pad=5, labelsize=7.5)
        axis.set_xlim(date(2023, 1, 1), date(2027, 1, 5))
        axis.axvspan(date(2026, 12, 4), date(2026, 12, 6), color='#AAB8C3', alpha=.35, lw=0)
    dd.get_xticklabels()[-1].set_ha('right')
    fig.subplots_adjust(left=.082, right=.987, top=.82, bottom=.12)
    fig.savefig(chart_path, dpi=220, facecolor='white')
    plt.close(fig)


class Brief:
    def __init__(self, path, end):
        from matplotlib import font_manager
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfgen.canvas import Canvas
        for key, weight in [('D', 'normal'), ('DB', 'bold')]:
            pathfont = font_manager.findfont(font_manager.FontProperties(family='DejaVu Sans', weight=weight))
            pdfmetrics.registerFont(TTFont(key, pathfont))
        pdfmetrics.registerFontFamily('D', normal='D', bold='DB', italic='D', boldItalic='DB')
        self.c = Canvas(str(path), pagesize=(612, 792), invariant=1, pageCompression=1)
        self.c.setTitle('SPP Virtual Trading | CurrentIQ Investor Brief')
        self.c.setAuthor('CurrentIQ LLC')
        self.c.setCreator('CurrentIQ Research')
        self.c.setSubject(f'Published record through {end}; prepared {PREPARED_DATE}; transaction-fees-only baseline')
        self.end = end
        self.page = 0

    def text(self, text, x, y, size=10, bold=False, color=NAVY, align='left'):
        from reportlab.lib.colors import HexColor
        self.c.setFillColor(HexColor(color))
        self.c.setFont('DB' if bold else 'D', size)
        {'left': self.c.drawString, 'right': self.c.drawRightString, 'center': self.c.drawCentredString}[align](x, y, text)

    def paragraph(self, text, x, top, width=516, size=10, leading=14, color=NAVY, bold=False):
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.platypus import Paragraph
        from reportlab.lib.colors import HexColor
        p = Paragraph(text, ParagraphStyle('body', fontName='DB' if bold else 'D', fontSize=size,
                       leading=leading, textColor=HexColor(color), spaceAfter=0))
        _, height = p.wrap(width, 1000)
        p.drawOn(self.c, x, top - height)
        return top - height

    def box(self, x, top, w, h, fill=PALE, radius=4):
        from reportlab.lib.colors import HexColor
        self.c.setFillColor(HexColor(fill))
        self.c.roundRect(x, top - h, w, h, radius, fill=1, stroke=0)

    def section(self, text, top):
        self.text(text, 48, top, 12.2, True)
        return top - 11

    def table(self, rows, widths, top, size=9.0, right=(), row_heights=None, padding=6):
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.platypus import Table, TableStyle, Paragraph
        from reportlab.lib.colors import HexColor
        body = []
        for i, row in enumerate(rows):
            line = []
            for j, cell in enumerate(row):
                style = ParagraphStyle('cell', fontName='DB' if i == 0 else 'D', fontSize=size,
                                       leading=size + 3, textColor=HexColor(NAVY), alignment=2 if j in right else 0)
                line.append(Paragraph(str(cell), style))
            body.append(line)
        t = Table(body, colWidths=widths, rowHeights=row_heights, hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), HexColor(PALE)),
                              ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                              ('LEFTPADDING', (0, 0), (-1, -1), 8),
                              ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                              ('TOPPADDING', (0, 0), (-1, -1), padding),
                              ('BOTTOMPADDING', (0, 0), (-1, -1), padding),
                              ('LINEBELOW', (0, 0), (-1, -1), .45, HexColor(GRID))]))
        _, height = t.wrap(516, 720)
        t.drawOn(self.c, 48, top - height)
        return top - height

    def new_page(self, label):
        from reportlab.lib.colors import HexColor
        if self.page:
            self.c.showPage()
        self.page += 1
        self.c.setStrokeColor(HexColor(NAVY))
        self.c.setLineWidth(4)
        self.c.line(48, 754, 564, 754)
        self.text('CurrentIQ', 48, 731, 13.2, True)
        self.text('SPP / ' + label.upper(), 564, 732, 8.2, color=MUTED, align='right')
        self.c.setStrokeColor(HexColor(GRID))
        self.c.setLineWidth(.5)
        self.c.line(48, 719, 564, 719)
        self.c.line(48, 41, 564, 41)
        self.text(f'Prepared {short_date(PREPARED_DATE)} {PREPARED_DATE[:4]}  |  Priced records through '
                  f'{short_date(self.end)} {self.end[:4]}  |  Hypothetical research', 48, 29, 7.1, color=MUTED)
        self.text(f'{self.page} / 3', 564, 29, 7.1, color=MUTED, align='right')

    def sources(self, html):
        self.paragraph(html, 48, 57, size=7.5, leading=10, color=MUTED)


def build_pdf(meta, rows, metrics, risk, chart_path):
    from reportlab.lib.utils import ImageReader
    url = 'https://github.com/jameskim247/spp-track-record/blob/' + meta['source_commit'] + '/'
    ledger = url + 'data/core/daily.csv'
    coverage = url + 'data/core/publication.json'
    riskurl = url + 'data/risk/stress.md'
    reconciliation_url = url + 'data/core/reconciliation.csv'
    official = 'https://www.spp.org/documents/76798/2025_annual_state_of_the_market_report.pdf'
    join = 'https://www.spp.org/stakeholder-center/join-spp/'
    overview = 'https://github.com/jameskim247/spp-track-record/blob/main/data/docs/spp-investor-overview.md'
    source = lambda label, link: f'<link href="{escape(link, {chr(34): "&quot;"})}" color="{TEAL}">{label}</link>'
    cases = {r['case_id']: r for r in risk}
    summer = cases['july-september-2023-drawdown']
    july = cases['july-2024-loss-cluster']
    elliott = cases['elliott-2022']
    july_day = next(r for r in rows if r['date'] == july['worst_date'])
    unavailable = next(r for r in read_csv('data/core/reconciliation.csv') if r['date'] == '2024-08-10')
    b = Brief(DOCS / 'currentiq-spp-investor-brief.pdf', metrics['end'])
    end = date.fromisoformat(metrics['end'])

    b.new_page('Partnership overview')
    b.text('SYSTEMATIC DAY-AHEAD / REAL-TIME TRADING', 48, 696, 9, True, TEAL)
    b.text('SPP Virtual Trading', 48, 662, 28, True)
    b.text('A capital and execution partnership', 48, 640, 14.1, color=TEAL)
    b.paragraph('CurrentIQ seeks a partner to evaluate a systematic SPP virtual portfolio. Proprietary research '
                'and daily portfolios would be combined with the partner\'s market access, execution, collateral and risk mandate.',
                48, 622, size=10.2, leading=13.5)
    cards = [(f"${number(Decimal(metrics['net']) / Decimal(1000000), 2)}m", f'Modeled P&amp;L<br/>through {short_date(metrics["end"])} {end.year}'),
             (f"${number(Decimal(metrics['max_drawdown']) / Decimal(1000))}k", 'Maximum observed<br/>daily-close drawdown'),
             (f"{metrics['positive_complete_months']} of {metrics['complete_months']}", 'Positive complete months<br/>Jan 2023-Nov 2026'),
             (number(metrics['common_sharpe']['value'], 3), 'Annualized P&amp;L Sharpe<br/>Jan 2024-Nov 2026')]
    for x, (value, label) in zip((48, 180, 312, 444), cards):
        b.box(x, 570, 120, 67)
        b.text(value, x + 10, 536, 22, True)
        b.paragraph(label, x + 10, 526, width=100, size=7.6, leading=10, color=MUTED)
    b.box(48, 492, 516, 37)
    b.paragraph(f"<b>Evidence basis:</b> 1 Jan 2023-{short_date(metrics['end'])} {end.year}; {number(metrics['priced_days'])} priced days combining backtest, historical replay "
                f"and {metrics['cohorts']['forward_paper']['days']} forward paper dates.",
                60, 483, width=492, size=8.5, leading=11.3)
    b.c.drawImage(ImageReader(str(chart_path)), 48, 244, width=516, height=206, mask='auto')
    b.section('Results through the latest settled operating day', 229)
    table = [['Period', 'Days', 'Transaction fees', 'Modeled P&amp;L']]
    for year, entry in metrics['years'].items():
        label = year if year != str(end.year) else f'{year} through {short_date(metrics["end"])}'
        table.append([label, number(entry['days']), money(entry['deductions']), '<b>' + money(entry['net']) + '</b>'])
    bottom = b.table(table, [177, 67, 136, 136], 217, size=8.8, right=(1, 2, 3), padding=5)
    bottom = b.paragraph(f"Gross spread P&amp;L: <b>{money(metrics['gross'])}</b>; transaction fees: <b>{money(metrics['transaction_fees'])}</b>. "
                'Days count priced observations; December is partial. Combined totals span three evidence cohorts and do not measure returns on a verified capital base.',
                48, bottom - 8, size=8.1, leading=10.6, color=MUTED)
    assert bottom >= 67, f'Page 1 body enters footer: {bottom}'
    b.sources('Sources: ' + source('daily ledger', ledger) + ' / ' + source('record coverage', coverage)
              + ' / ' + source('full overview', overview) + ' | Dated snapshot')

    b.new_page('Risk and economics')
    b.text('OBSERVED LOSSES, TRANSACTION FEES AND CAPITAL', 48, 696, 9, True, TEAL)
    b.text('Losses and economics to assess', 48, 666, 23, True)
    b.paragraph('INC offers sell day ahead and buy back in real time; DEC bids take the reverse position. '
                'The daily record exposes both adverse energy spreads and losses after transaction fees.', 48, 646, size=9.7, leading=13)
    b.section('Observed losses in the portfolio', 607)
    losses = [
        ['Episode', 'Observed result and implication'],
        [f"<b>Summer 2023</b><br/>Peak: {short_date(summer['peak_date'])}<br/>Trough: {short_date(summer['trough_date'])}",
         f"<b>{money(abs(Decimal(summer['max_pnl_drawdown'])))} drawdown.</b> Gross spread P&amp;L was +{money(summer['gross_pnl'])} "
         f"while transaction fees were {money(Decimal(summer['gross_pnl']) - Decimal(summer['pnl']))}. "
         f"The prior peak was recovered on {short_date(summer['recovery_date'])}."],
        ['<b>July 2024</b><br/>Loss window: 6-10 July',
         f"<b>{money(july['pnl'])} over five days; {money(july['worst_day_pnl'])} on 9 July.</b> "
         f"That day's gross spread loss was {money(abs(Decimal(july_day['gross_pnl'])))}. "
         f"Case drawdown was {money(abs(Decimal(july['max_pnl_drawdown'])))}; the 6 July peak was recovered on {short_date(july['recovery_date'])}."]
    ]
    bottom = b.table(losses, [155, 361], 595, size=8.6)
    b.paragraph('These are daily-close losses. Intraday liquidity, outstanding settlement obligations and future loss limits '
                'require a separate capital assessment.', 48, bottom - 8, size=8.5, leading=11, color=MUTED)
    y = bottom - 47
    b.section('One modeled result; three additional-cost scenarios', y)
    y -= 12
    b.box(48, y, 516, 62)
    b.paragraph(f"<b>Gross {money(metrics['gross'], 2)} - transaction fees {money(metrics['transaction_fees'], 2)}<br/>"
                f"= net {money(metrics['net'], 2)}.</b><br/>"
                f"Fees include SPP administration, revenue-neutrality uplift and make-whole allocations. {len(metrics['flagged_rate_dates'])} dates "
                'carry flagged uplift-rate estimates pending published components; see the reconciliation.',
                59, y - 6, width=494, size=8.3, leading=11)
    costrows = [['Added cost / cleared leg-MWh', 'Modeled P&amp;L', 'Max. drawdown', 'Positive months']]
    for rate, entry in metrics['sensitivities'].items():
        label = 'None: baseline model' if rate == '0' else '+$' + rate
        costrows.append([label, money(entry['total']), money(entry['max_drawdown']),
                         f"{entry['positive_complete_months']} / {entry['complete_months']}"])
    bottom = b.table(costrows, [190, 116, 105, 105], y - 71, size=8.4, right=(1, 2, 3), padding=5)
    b.paragraph('Scenarios hold awards and volume fixed. Reconcile actual virtual fees, uplift and make-whole allocations '
                'with the participant. Added costs are sensitivities; financing, overhead, actual impact and resettlements remain to be assessed.',
                48, bottom - 8, size=8.3, leading=11, color=MUTED)
    y = bottom - 50
    b.section('Translate the displayed size into a desk mandate', y)
    bottom = b.paragraph(f"<b>Daily submitted leg-MWh:</b> median {number(metrics['volumes']['placed_mw']['median'])}; "
                f"maximum {number(metrics['volumes']['placed_mw']['maximum'])}. <b>Cleared:</b> median "
                f"{number(metrics['volumes']['awarded_mw']['median'])}; maximum {number(metrics['volumes']['awarded_mw']['maximum'])}. "
                'Each hourly leg is counted separately; daily totals are not simultaneous MW or collateral.',
                48, y - 13, size=8.3, leading=11)
    bottom = b.paragraph(f"<b>10 Aug 2024:</b> the {number(unavailable['placed_mw'])} leg-MWh submission is retained with zero awards and zero P&amp;L. "
                f"The five best days contribute {number(Decimal(metrics['top_five_share']) * 100, 1)}% of total P&amp;L; "
                f"removing them leaves ${number(Decimal(metrics['excluding_top_five']) / Decimal(1000000), 2)}m.",
                48, bottom - 8, size=8.3, leading=11)
    bottom = b.paragraph(f"<b>Supplementary diagnostic:</b> Elliott, 21-26 Dec 2022, earned {money(elliott['pnl'])} "
                f"after an opening {money(abs(Decimal(elliott['worst_day_pnl'])))} loss. "
                'It is outside the displayed 2023-2026 record and does not cap future losses.',
                48, bottom - 10, size=8.1, leading=10.6, color=MUTED)
    assert bottom >= 67, f'Page 2 body enters footer: {bottom}'
    b.sources('Sources: ' + source('settlement reconciliation', reconciliation_url) + ' / ' + source('risk and recovery', riskurl)
              + ' / ' + source('SPP market mechanics and charges', official))

    b.new_page('Partnership and next steps')
    b.text('A SCOPED COMMERCIAL ENGAGEMENT', 48, 696, 9, True, TEAL)
    b.text('A path to a partner decision', 48, 665, 25, True)
    steps = [
        ('01', 'Technical review',
         'Inspect normal and adverse days. Reconcile input timing, historical selection, bid construction, award rules and modeled costs. Agree on the portfolio and size to evaluate.'),
        ('02', 'Paid execution and capital assessment',
         'Map one portfolio to an SPP Market Participant arrangement. Deliver bid-format and settlement reviews, exposure diagnostics, collateral and liquidity analysis, and a proposed forward mandate.'),
        ('03', 'Frozen, independently witnessed evaluation',
         'Fix strategy, benchmark, size, cutoff and loss limits before measurement. Preserve first receipts and reconcile proposed bids through awards and settlement. Make a separate capital decision afterward.')
    ]
    top = 618
    for num, title, body in steps:
        b.text(num, 48, top - 4, 23, True, TEAL)
        b.text(title, 87, top, 13, True)
        end = b.paragraph(body, 87, top - 12, width=477, size=10.2, leading=14.4)
        top = end - 30
    roles = [['CurrentIQ would provide', 'Partner would provide'],
             ['Research, model maintenance and daily portfolios; agreed bid files; exposure diagnostics and reconciliation support.',
              'SPP market access and execution; collateral and funding; settlement access; portfolio risk approval and oversight.']]
    bottom = b.table(roles, [258, 258], top + 3, size=9.8)
    bottom = b.paragraph('CurrentIQ retains its existing models and software; partner use rights and commercial terms would be defined by agreement.',
                          48, bottom - 14, size=10, leading=14)
    top = bottom - 19
    b.box(48, top, 516, 52, NAVY)
    b.text('Discuss a scoped execution assessment', 61, top - 20, 12.6, True, '#FFFFFF')
    b.paragraph('James Kim, PhD / Founder and CEO, CurrentIQ LLC / '
                '<link href="mailto:james@currentiq.app" color="#FFFFFF">james@currentiq.app</link>',
                61, top - 29, width=490, size=8.8, leading=12, color='#FFFFFF')
    bottom = b.paragraph('PhD, applied economics, Purdue; research at Lawrence Berkeley National Laboratory; '
                'virtual and FTR trading experience at Tenaska Power Services. Team information supplied by CurrentIQ.',
                48, top - 63, size=8.1, leading=11, color=MUTED)
    bottom = b.paragraph(f"<b>Sharpe calculation:</b> {number(metrics['common_sharpe']['value'], 3)} for 1 Jan 2024-30 Nov 2026 "
                f"({number(metrics['common_sharpe']['observations'])} daily observations). Mean modeled daily dollar P&amp;L "
                'divided by its sample standard deviation, multiplied by sqrt(365), with a zero benchmark. '
                'The calculation uses the transaction-fees-only P&amp;L series.',
                48, bottom - 19, size=8.1, leading=11, color=MUTED)
    assert bottom >= 67, f'Page 3 body enters footer: {bottom}'
    b.sources('Sources: ' + source('SPP participation', join)
              + ' / ' + source('methodology and team sources', overview))
    b.c.save()


def main():
    meta, all_rows, rows, publication, risk = load_inputs()
    metrics, series = build_exhibits(meta, rows, publication)
    with TemporaryDirectory(prefix='currentiq-spp-brief-') as workdir:
        chart_path = Path(workdir) / 'performance.png'
        draw_chart(metrics, series, chart_path)
        build_pdf(meta, rows, metrics, risk, chart_path)
    print(f"Built self-contained 3-page brief from {meta['source_commit']}; "
          f"{len(rows):,} priced rows through {rows[-1]['date']}, net {money(metrics['net'])}.")


if __name__ == '__main__':
    main()
