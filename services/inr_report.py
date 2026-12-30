import base64
import hashlib
"""INR management reporting. All amounts remain integer paise until display."""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
import re

import pandas as pd


def paise(value):
    raw = str(value).strip().replace('₹', '').strip()
    if not re.fullmatch(r'(?:\d+|\d{1,2}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?', raw):
        raise ValueError('Expected a non-negative INR amount with at most two decimals')
    if len(raw) > 22:
        raise ValueError('Amount out of range')
    return int(Decimal(raw.replace(',', '')) * 100)


def money(n):
    whole, fraction = divmod(abs(n), 100)
    digits = str(whole)
    parts = [digits[-3:]]
    digits = digits[:-3]
    while digits:
        parts.insert(0, digits[-2:])
        digits = digits[:-2]
    return ('-₹' if n < 0 else '₹') + ','.join(parts) + f'.{fraction:02d}'


def metrics(sales, cost):
    profit = sales - cost
    margin = (Decimal(profit * 100) / sales).quantize(Decimal('.01'), rounding=ROUND_HALF_UP) if sales else None
    return sales, cost, profit, 'N/A' if margin is None else f'{margin}%'


def calculate(df, date, sales, cost, product, pattern):
    fields = [date, sales, cost, product]
    if df.empty or len(set(fields)) != 4 or not df.columns.is_unique:
        raise ValueError('Select four distinct fields from a nonempty sheet.')
    months, products = defaultdict(list), defaultdict(list)
    total_sales = total_cost = 0
    for row, (day, rev, expense, name) in enumerate(df[fields].itertuples(index=False, name=None), 1):
        try:
            stamp = pd.to_datetime(day, format=pattern, errors='raise')
            month = stamp.strftime('%Y-%m')
            r, c = paise(rev), paise(expense)
        except (ValueError, TypeError, OverflowError) as error:
            raise ValueError(f'Check date and INR amounts at data row {row}.') from error
        label = '' if pd.isna(name) else str(name).strip()
        months[month].append((r, c))
        products[label or 'Unassigned'].append((r, c))
        total_sales += r
        total_cost += c
    result = {'Total': {'All': metrics(total_sales, total_cost)}}
    for title, groups in [('Month', months), ('Product', products)]:
        rows = {k: metrics(sum(r for r, _ in v), sum(c for _, c in v))
                for k, v in sorted(groups.items())}
        for i, target in enumerate(result['Total']['All'][:3]):
            if sum(line[i] for line in rows.values()) != target:
                raise ValueError('Reconciliation failed. Check source rows.')
        result[title] = rows
    return result


def spikes(report):
    months = report['Month']
    flagged = []
    for month, row in months.items():
        prior = str(pd.Period(month, freq='M') - 1)
        if prior in months and 0 < months[prior][1] * 125 <= row[1] * 100:
            flagged.append(month)
    return flagged


def narrative(report, hindi=False):
    r, c, p, m = report['Total']['All']
    labels = ('बिक्री', 'लागत', 'लाभ', 'मार्जिन') if hindi else ('Sales', 'Costs', 'Profit', 'Margin')
    return ' · '.join(f'{k} {v}' for k, v in zip(labels, [money(r), money(c), money(p), m]))


def ai_prompt(report, hindi):
    # Only calculated figures leave the app. No labels, filenames or raw records.
    r, c, p, m = report['Total']['All']
    lang = 'Hindi' if hindi else 'English'
    return (f'Write two factual sentences in {lang} without inferring causes. INR amounts '
            f'in paise (divide by 100): sales {r}, supplied costs {c}, profit {p}. '
            f'Margin {m}. Months with costs up at least 25%: {len(spikes(report))}.')


def workbook(report, brand=None):
    brand = brand or {}
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    book = Workbook()
    flags = set(spikes(report))
    book.remove(book.active)
    for title, rows in report.items():
        sheet = book.create_sheet(title)
        sheet.append([brand.get('name', 'Financial Data Analyzer Pro'), 'INR', 'Supplied costs'])
        sheet['A1'].data_type = 's'
        if brand.get('logo'):
            from openpyxl.drawing.image import Image
            logo = Image(BytesIO(base64.b64decode(brand['logo'])))
            ratio = min(120/logo.width, 42/logo.height)
            logo.width, logo.height = logo.width*ratio, logo.height*ratio
            sheet.add_image(logo, 'E1')
            sheet.row_dimensions[1].height = 36
        sheet.append([title, 'Sales', 'Costs', 'Profit', 'Margin', 'Review'])
        for key, (r, c, p, m) in rows.items():
            if max(r, c) > 999999999999999:
                raise ValueError('Amount exceeds Excel precision.')
            sheet.append([key, r/100, c/100, p/100, m,
                          'Costs up 25%+' if title == 'Month' and key in flags else ''])
            sheet.cell(sheet.max_row, 1).data_type = 's'
            for cell in sheet[sheet.max_row][1:4]:
                cell.number_format = '#,##0.00'
        for cell in sheet[2]:
            cell.font = Font(color='FFFFFF', bold=True)
            cell.fill = PatternFill('solid', fgColor='12465A')
        for col in 'ABCDEF':
            sheet.column_dimensions[col].width = 32 if col == 'A' else 19
        sheet.freeze_panes = 'B3'
    out = BytesIO()
    book.save(out)
    return out.getvalue()


def pdf(report, brand=None):
    brand = brand or {}
    from reportlab.pdfgen.canvas import Canvas
    out = BytesIO()
    doc = Canvas(out, pagesize=(700, 520))
    flags = set(spikes(report))
    for title in ('Total', 'Month'):
        items = list(report[title].items())
        for offset in range(0, len(items), 16):
            doc.setFillColorRGB(.06, .24, .33)
            doc.setFont('Helvetica-Bold', 17)
            doc.drawString(32, 475, brand.get('name', 'Financial Data Analyzer Pro') + '   /   INR summary')
            if brand.get('logo'):
                from reportlab.lib.utils import ImageReader
                doc.drawImage(ImageReader(BytesIO(base64.b64decode(brand['logo']))),
                              560, 462, 100, 50, preserveAspectRatio=True, mask='auto')
            doc.setFont('Helvetica', 10)
            doc.drawString(32, 448, 'Profit uses supplied costs only. Product detail is in Excel. * Costs rose 25% or more versus the previous month.')
            for i, (key, values) in enumerate([(title, ['Sales', 'Costs', 'Profit', 'Margin'])] + items[offset:offset+16]):
                y = 410 - i*22
                doc.setFont('Helvetica' if i else 'Helvetica-Bold', 10)
                doc.drawString(32, y, key + (' *' if key in flags else ''))
                for x, value in zip([240, 395, 550, 662], values):
                    doc.drawRightString(x, y, money(value).replace('₹','') if isinstance(value,int) else value)
            doc.showPage()
    doc.save()
    return out.getvalue()


def dashboard(st, scope, actor, role, factory, profile=None):
    profile = profile or {}
    brand = {k: profile[k] for k in ('name', 'logo') if k in profile}
    from services.pilot import approve, versions, retrieve, fingerprint
    from services.insights import overview
    from sqlalchemy.exc import SQLAlchemyError

    with st.expander('Approved INR reports'):
        if st.checkbox('Load up to 100 recent approvals'):
            try:
                records = versions(factory, scope)
                if records:
                    options = {v: f'#{v} • {when} UTC • {user}' for v, user, when in records}
                    version = st.selectbox('Approved version', list(options), format_func=options.get)
                    saved = retrieve(factory, scope, version)
                    if saved:
                        st.caption(f"{saved['rows']} rows • {saved['duplicates']} repeated rows")
                        st.write(narrative(saved['report']))
                        st.download_button('Approved Excel', workbook(saved['report'], saved.get('brand')), f'approved-{version}.xlsx')
                        st.download_button('Approved PDF', pdf(saved['report'], saved.get('brand')), f'approved-{version}.pdf')
                else:
                    st.info('No approved reports in this workspace.')
            except SQLAlchemyError:
                st.warning('History unavailable. Check database initialization.')

    st.subheader('INR business report')
    st.caption('One INR ledger per report. Use positive costs and exclude totals. Excel uses the first sheet.')
    source = st.file_uploader('Ledger', type=['csv','xlsx','xls'], key='inr_ledger')
    if source is None:
        return
    if source.size > 10_000_000:
        st.error('Pilot limit: 10 MB.')
        return
    reader = pd.read_csv if source.name.lower().endswith('.csv') else pd.read_excel
    try:
        df = reader(BytesIO(source.getvalue()), dtype=object, keep_default_na=False)
    except Exception:
        st.error('Cannot read this ledger. Check the file type and sheet.')
        return
    st.dataframe(df.head(5), hide_index=True)
    with st.container():
        cols = st.columns(4)
        fields = [col.selectbox(label, df.columns, index=None) for col, label in
                  zip(cols, ['Date', 'Sales', 'Cost', 'Product'])]
        pattern = st.selectbox('Date format', ['%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%m/%d/%Y'])
        hindi = st.radio('Summary', ['English','हिन्दी'], horizontal=True) == 'हिन्दी'
    if None in fields:
        st.info('Map all four columns.')
        return
    duplicates = int(df.duplicated().sum())
    blanks = int(df[fields[-1]].astype(str).str.strip().eq('').sum())
    st.caption(f'{len(df)} rows • {blanks} missing product labels will be grouped as Unassigned.')
    mapping_key = str((source.file_id, fields, pattern))
    if duplicates:
        st.warning(f'{duplicates} repeated rows after the first occurrence. No rows removed.')
        st.dataframe(df[df.duplicated(keep=False)].head(20))
        if not st.checkbox('These repeats represent separate transactions.', key='repeat'+mapping_key):
            return
    if not st.checkbox('I verified INR, column mapping and exclusion of subtotal rows.', key=mapping_key):
        return
    try:
        report = calculate(df, *fields, pattern)
        excel = workbook(report, brand)
    except ValueError as exc:
        st.error(str(exc))
        return
    st.success(f'{len(df)} rows • monthly and product totals reconcile')
    overview(st, report, money)
    margin = report['Total']['All'][3]
    if margin != 'N/A' and float(margin[:-1]) < profile.get('margin', 10):
        st.warning(f"Margin below the configured {profile.get('margin', 10)}% threshold.")
    st.write(narrative(report, hindi))
    snapshot = dict(report=report, brand=brand, rows=len(df), duplicates=duplicates, fields=fields,
                    date_format=pattern, source_digest=hashlib.sha256(source.getvalue()).hexdigest())
    if role in ('reviewer', 'admin'):
        if st.button('Approve and save this version', key=fingerprint(snapshot)):
            try:
                number = approve(factory, scope, actor, role, snapshot)
                st.success(f'Approved version #{number}. Load approved reports to retrieve it.')
            except SQLAlchemyError:
                st.error('Approval unavailable. Verify database configuration and table setup.')
    else:
        st.caption('Draft only. A reviewer must approve this ledger.')
    for title in ['Month', 'Product']:
        rows = report[title]
        st.dataframe(pd.DataFrame([[k, money(r), money(c), money(p), m]
                                   for k, (r,c,p,m) in rows.items()],
                                  columns=[title,'Sales','Cost','Profit','Margin']),
                     hide_index=True, use_container_width=True)
    if spikes(report):
        st.warning('Costs rose at least 25% versus the previous calendar month: ' + ', '.join(spikes(report)))
    st.download_button('Draft Excel detail', excel, 'INR-report.xlsx')
    st.download_button('Draft PDF summary', pdf(report, brand), 'INR-summary.pdf')
    if st.button('Send totals and spike count to OpenAI for a draft summary'):
        from services.openai_service import OpenAIService
        try:
            answer = OpenAIService().analyze_financial_data({}, 'custom_analysis', ai_prompt(report, hindi))
            st.text(answer['analysis'])
        except Exception:
            st.warning('AI unavailable. Verified totals remain available.')
