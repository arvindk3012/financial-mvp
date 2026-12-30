"""Local statement analysis. No descriptions are persisted or sent to a provider."""
import re
from io import BytesIO
from decimal import Decimal
import pandas as pd
from services.inr_report import paise, money

RULES = {
    'Housing': 'rent|lease',
    'Utilities': 'electricity|broadband|water bill|recharge',
    'Food': 'swiggy|zomato|grocery|restaurant',
    'Transport': 'fuel|uber|ola|metro|petrol',
    'Debt payments': 'emi|loan repayment',
    'Fees': 'charges|fee|commission',
    'Transfers': 'neft|imps|rtgs|transfer',
}


def category(description):
    for label, terms in RULES.items():
        if re.search(r'\b(' + terms + r')\b', str(description), re.I):
            return label
    return 'Other'


def statement(frame, fields, pattern):
    if frame.empty or len(set(fields)) != 4 or not frame.columns.is_unique:
        raise ValueError('Use four distinct fields on a non-empty statement.')
    rows = []
    for index, (day, text, debit, credit) in enumerate(frame[fields].itertuples(index=False, name=None), 1):
        try:
            month = pd.to_datetime(day, format=pattern).strftime('%Y-%m')
            out, inc = [paise(v) if str(v).strip() else 0 for v in (debit, credit)]
            if bool(out) == bool(inc):
                raise ValueError
        except (ValueError, TypeError, OverflowError) as exc:
            raise ValueError(f'Check data row {index}. Use a valid date and one positive debit or credit.') from exc
        rows.append((month, category(text) if out else 'Inflow', out, inc))
    return pd.DataFrame(rows, columns=['Month', 'Category', 'Debit', 'Credit'], dtype=object)


def forecast(monthly, balance):
    last = pd.Period(max(monthly), freq='M')
    periods = [str(last-i) for i in range(3)]
    if not all(key in monthly for key in periods):
        raise ValueError('Three consecutive months through the latest month are required.')
    net = sum(monthly[key] for key in periods)
    return {str(last+i): balance + round(Decimal(net*i)/3) for i in (1, 2, 3)}


def bank_view(st, profile):
    st.subheader('Bank cash flow')
    st.caption('INR • CSV or first Excel sheet • separate debit and credit columns. '
               'Transfers are included in cash movements. Categories are keyword estimates.')
    source = st.file_uploader('Bank statement', type=['csv','xlsx','xls'], key='bank_file')
    if source is None:
        return
    if source.size > 10000000:
        st.error('Choose a file under 10 MB.')
        return
    try:
        reader = pd.read_csv if source.name.lower().endswith('.csv') else pd.read_excel
        df = reader(BytesIO(source.getvalue()), dtype=object, keep_default_na=False)
    except Exception:
        st.error('Unable to read the statement.')
        return
    fields = [col.selectbox(label, df.columns, index=None, key='bank_'+label)
              for col, label in zip(st.columns(4), ['Date','Description','Debit','Credit'])]
    fmt = st.selectbox('Statement date format', ['%d/%m/%Y','%Y-%m-%d','%d-%m-%Y','%m/%d/%Y'])
    if None in fields:
        return
    if df.duplicated().any() and not st.checkbox(
            f'Include {df.duplicated().sum()} exact repeat rows after review', key='bank'+source.file_id):
        st.dataframe(df[df.duplicated(keep=False)].head(20))
        return
    try:
        data = statement(df, fields, fmt)
    except ValueError as exc:
        st.error(str(exc))
        return
    debit, credit = sum(data.Debit), sum(data.Credit)
    for col, label, value in zip(st.columns(3), ['Inflow','Outflow','Net movement'], [credit,debit,credit-debit]):
        col.metric(label, money(value))
    by_month = data.groupby('Month')[['Credit','Debit']].sum()
    net = (by_month.Credit - by_month.Debit).to_dict()
    st.bar_chart(by_month.astype(float)/100)
    groups = data[data.Debit > 0].groupby('Category').Debit.sum().sort_values(ascending=False)
    st.dataframe(groups.map(money).rename('Outflow'), use_container_width=True)
    limit = profile.get('cost_limit', 90)
    if credit and debit*100 >= limit*credit:
        st.warning(f'Outflow reached at least {limit}% of inflow.')
    elif not credit:
        st.warning('No inflows recorded.')
    st.subheader('Three-month cash scenario')
    st.caption('Assumes the average net movement of the last three months continues. '
               'Only use complete calendar months. This estimate excludes new commitments.')
    balance = st.text_input('Closing balance in INR at the end of '+max(net), key='balance'+source.file_id)
    if balance:
        try:
            amount = paise(balance[1:]) * -1 if balance.startswith('-') else paise(balance)
            result = forecast(net, amount)
            st.dataframe(pd.DataFrame({'Month': list(result), 'Estimated balance': [money(v) for v in result.values()]}),
                         hide_index=True)
            if min(result.values()) < profile.get('reserve', 0)*100:
                st.warning('Projected balance falls below the configured cash reserve.')
        except ValueError as exc:
            st.info(str(exc))
