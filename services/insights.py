import pandas as pd
import plotly.graph_objects as go


def growth(current, previous):
    if previous is None or previous <= 0:
        return 'N/A'
    return f'{(current - previous) * 100 / previous:+.2f}%'


def comparisons(report):
    rows = []
    months = report['Month']
    for month in sorted(months):
        current = months[month]
        row = {'Period': month}
        for lag, title in [(1, 'MoM'), (12, 'YoY')]:
            prior = months.get(str(pd.Period(month, freq='M') - lag))
            for i, label in enumerate(('Sales', 'Costs', 'Profit')):
                row[f'{label} {title}'] = growth(current[i], prior[i] if prior else None)
        rows.append(row)
    return rows


def overview(st, report, money):
    r, c, p, margin = report['Total']['All']
    cols = st.columns(4)
    for col, title, val in zip(cols, ('Sales', 'Supplied costs', 'Profit', 'Margin'),
                               (money(r), money(c), money(p), margin)):
        col.metric(title, val)
    losses = sum(values[2] < 0 for values in report['Month'].values())
    products = sum(values[2] < 0 for values in report['Product'].values())
    st.caption(f'Loss-making months: {losses} of {len(report["Month"])}  •  '
               f'Loss-making products: {products} of {len(report["Product"])}')
    months = sorted(report['Month'])
    fig = go.Figure()
    for i, (title, color) in enumerate([('Sales', '#087F78'), ('Costs', '#DB8650'), ('Profit', '#507CC0')]):
        points = [report['Month'][key][i] for key in months]
        fig.add_bar(name=title, x=months, y=[n/100 for n in points], marker_color=color,
                    text=[money(n) for n in points], textposition='none',
                    hovertemplate='%{x} • %{text}<extra>%{fullData.name}</extra>')
    fig.update_layout(height=320, legend_orientation='h', xaxis_type='category',
                      yaxis_title='INR', margin=dict(t=15, b=15, l=10, r=10))
    st.plotly_chart(fig, use_container_width=True)
    st.subheader('Calendar comparisons')
    st.caption('MoM compares the prior month. YoY compares the same month last year. '
               'N/A indicates a missing or non-positive baseline. Partial months are included.')
    st.dataframe(pd.DataFrame(comparisons(report)), hide_index=True, use_container_width=True)
