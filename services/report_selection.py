"""Build a report from the selected periods without changing the uploaded frame."""
from services.integrated_financial_processor import IntegratedFinancialProcessor


def selected_report(file_data, periods):
    frame = file_data['data']
    result = file_data.get('analysis_results', {})
    available = set(result.get('time_periods', ()))
    if not available or set(periods) == available:
        return frame, result
    if not periods or not set(periods).issubset(available):
        raise ValueError('Select at least one valid period.')
    orientation = result['structure']['time_orientation']
    if orientation == 'columns':
        selected = frame.drop(columns=list(available.difference(periods)))
    elif orientation == 'rows':
        selected = frame[frame.iloc[:, 0].astype(str).isin(periods)].reset_index(drop=True)
    else:
        raise ValueError('Cannot identify period fields.')
    processor = IntegratedFinancialProcessor()
    structure = processor._detect_structure(selected)
    analysis = processor._perform_analysis(selected, structure)
    return selected, dict(statement_type=structure['statement_type'], analysis=analysis,
                          insights=processor._generate_insights(analysis, structure),
                          summary={'periods': ', '.join(periods)})
