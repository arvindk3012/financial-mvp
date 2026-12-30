import re
from html import escape
import pandas as pd
import io
import json
import csv
from typing import Dict, Any, List, Optional, Union
import logging
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import plotly.graph_objects as go
import plotly.io as pio
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)

class ExportService:
    """Service for exporting financial data in multiple formats"""
    
    def __init__(self):
        self.supported_formats = ['excel', 'csv', 'pdf', 'json', 'html']
        
    def export_data(
        self,
        data: Union[pd.DataFrame, Dict[str, Any]],
        format: str,
        filename: str,
        filters: Optional[Dict[str, Any]] = None,
        include_visualizations: bool = False
    ) -> bytes:
        """
        Export data in specified format
        
        Args:
            data: Data to export (DataFrame or analysis results dict)
            format: Export format (excel, csv, pdf, json, html)
            filename: Base filename (without extension)
            filters: Filters to apply before export
            include_visualizations: Whether to include charts (for PDF/HTML)
            
        Returns:
            File content as bytes
        """
        try:
            # Apply filters if provided
            if filters and isinstance(data, pd.DataFrame):
                data = self._apply_filters(data, filters)
            
            if isinstance(data, dict) and format in ('html','pdf'):
                tables = dict(data.get('by_factors', {}))
                for name in ('raw_data', 'dataframe'):
                    if isinstance(data.get(name), pd.DataFrame):
                        tables['Source rows'] = data[name]
                data = dict(data, by_factors=tables)
            if format == 'pptx':
                return self._slides(data)
            # Export based on format
            if format == 'excel':
                return self._export_to_excel(data, filename)
            elif format == 'csv':
                return self._export_to_csv(data, filename)
            elif format == 'pdf':
                return self._export_to_pdf(data, filename, include_visualizations)
            elif format == 'json':
                return self._export_to_json(data, filename)
            elif format == 'html':
                return self._export_to_html(data, filename, include_visualizations)
            else:
                raise ValueError(f"Unsupported format: {format}")
                
        except Exception as e:
            logger.error(f"Export failed: {e}")
            raise
    
    def _apply_filters(self, df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
        """Apply filters to dataframe"""
        filtered_df = df.copy()
        
        for column, filter_config in filters.items():
            if column not in filtered_df.columns:
                continue
            
            if isinstance(filter_config, dict):
                # Range filter
                if 'min' in filter_config:
                    filtered_df = filtered_df[filtered_df[column] >= filter_config['min']]
                if 'max' in filter_config:
                    filtered_df = filtered_df[filtered_df[column] <= filter_config['max']]
                if 'values' in filter_config:
                    filtered_df = filtered_df[filtered_df[column].isin(filter_config['values'])]
                if 'contains' in filter_config:
                    filtered_df = filtered_df[filtered_df[column].astype(str).str.contains(filter_config['contains'], case=False)]
            else:
                # Simple equality filter
                filtered_df = filtered_df[filtered_df[column] == filter_config]
        
        return filtered_df
    
    def _slides(self, data):
        from pptx import Presentation
        from pptx.util import Pt
        from textwrap import wrap
        deck = Presentation()
        def page(title, lines):
            slide = deck.slides.add_slide(deck.slide_layouts[1])
            slide.shapes.title.text = title
            body = slide.placeholders[1].text_frame
            body.text = "\n".join(lines)
            for paragraph in body.paragraphs:
                paragraph.font.size = Pt(18)

        summary = data.get("summary", {})
        lines = [f"{k}: {v}" for k,v in summary.items() if k != "report"]
        for item in data.get("insights", []):
            lines.extend(wrap(str(item), 60))
        for i in range(0, max(1, len(lines)), 9):
            page(summary.get("report", "Financial report"), lines[i:i+9])
        frame = data.get("dataframe")
        if isinstance(frame, pd.DataFrame):
            lines = [line for row in frame.itertuples(index=False, name=None)
                     for line in wrap(" | ".join(f"{k}: {v}" for k,v in zip(frame.columns,row)), 60)]
            for i in range(0, len(lines), 9):
                page("Source data", lines[i:i+9])
        out = io.BytesIO()
        deck.save(out)
        return out.getvalue()

    def _export_to_excel(self, data: Union[pd.DataFrame, Dict[str, Any]], filename: str) -> bytes:
        """Export to Excel with formatting"""
        buffer = io.BytesIO()
        
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            sheets_added = 0
            
            if isinstance(data, pd.DataFrame):
                # Single dataframe
                data.to_excel(writer, sheet_name='Data', index=False)
                self._format_excel_sheet(writer.sheets['Data'], data)
                sheets_added += 1
                
            elif isinstance(data, dict):
                # Multiple sheets from dictionary
                
                # Summary sheet
                if 'summary' in data and data['summary']:
                    summary_df = pd.DataFrame([data['summary']])
                    summary_df.to_excel(writer, sheet_name='Summary', index=False)
                    self._format_excel_sheet(writer.sheets['Summary'], summary_df)
                    sheets_added += 1
                
                # Main data
                if 'dataframe' in data and isinstance(data['dataframe'], pd.DataFrame) and not data['dataframe'].empty:
                    data['dataframe'].to_excel(writer, sheet_name='Data', index=False)
                    self._format_excel_sheet(writer.sheets['Data'], data['dataframe'])
                    sheets_added += 1
                
                # Raw data (for combined exports)
                if 'raw_data' in data and isinstance(data['raw_data'], pd.DataFrame) and not data['raw_data'].empty:
                    data['raw_data'].to_excel(writer, sheet_name='Raw_Data', index=False)
                    self._format_excel_sheet(writer.sheets['Raw_Data'], data['raw_data'])
                    sheets_added += 1
                
                # P&L by factors
                if 'by_factors' in data:
                    for i, (factor, factor_data) in enumerate(data['by_factors'].items()):
                        if isinstance(factor_data, pd.DataFrame) and not factor_data.empty:
                            # Ensure sheet name is unique and within Excel's 31 character limit
                            base_name = f'By_{factor}'.replace('/', '_').replace('\\', '_').replace(':', '_')
                            sheet_name = base_name[:28] + f'_{i}' if len(base_name) > 28 else base_name
                            sheet_name = sheet_name[:31]  # Final safety check
                            
                            try:
                                factor_data.to_excel(writer, sheet_name=sheet_name, index=False)
                                self._format_excel_sheet(writer.sheets[sheet_name], factor_data)
                                sheets_added += 1
                            except Exception as e:
                                logger.warning(f"Could not add sheet '{sheet_name}': {e}")
                
                # Insights
                if 'insights' in data and data['insights']:
                    insights_df = pd.DataFrame({'Insights': data['insights']})
                    insights_df.to_excel(writer, sheet_name='Insights', index=False)
                    sheets_added += 1
                
                # Metadata
                if 'metadata' in data and data['metadata']:
                    metadata_df = pd.DataFrame(list(data['metadata'].items()), columns=['Property', 'Value'])
                    metadata_df.to_excel(writer, sheet_name='Metadata', index=False)
                    sheets_added += 1
                
                # If no sheets were added, add a default sheet
                if sheets_added == 0:
                    default_df = pd.DataFrame({'Info': ['No data available for export']})
                    default_df.to_excel(writer, sheet_name='Info', index=False)
            for sheet in writer.sheets.values():
                for row in sheet:
                    for cell in row:
                        if cell.data_type == 'f':
                            cell.data_type = 's'
        
        buffer.seek(0)
        return buffer.getvalue()
        
        buffer.seek(0)
        return buffer.getvalue()
    
    def _format_excel_sheet(self, worksheet, df: pd.DataFrame):
        """Apply formatting to Excel worksheet"""
        # Header formatting
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1F77B4", end_color="1F77B4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        # Apply header formatting
        for col in range(1, len(df.columns) + 1):
            cell = worksheet.cell(row=1, column=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column = [cell for cell in column]
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column[0].column_letter].width = adjusted_width
        
        # Format numeric columns
        for col_idx, col_name in enumerate(df.columns, 1):
            if pd.api.types.is_numeric_dtype(df[col_name]):
                for row in range(2, len(df) + 2):
                    cell = worksheet.cell(row=row, column=col_idx)
                    if isinstance(cell.value, (int, float)):
                        if 'percent' in str(col_name).lower() or 'rate' in str(col_name).lower():
                            cell.number_format = '0.00%'
                        elif 'price' in str(col_name).lower() or 'amount' in str(col_name).lower():
                            cell.number_format = '$#,##0.00'
                        else:
                            cell.number_format = '#,##0.00'
    
    def _export_to_csv(self, data: Union[pd.DataFrame, Dict[str, Any]], filename: str) -> bytes:
        """Export to CSV"""
        buffer = io.StringIO()
        
        if isinstance(data, pd.DataFrame):
            data.to_csv(buffer, index=False)
        elif isinstance(data, dict):
            # Try to find the main dataframe
            if 'dataframe' in data and isinstance(data['dataframe'], pd.DataFrame):
                data['dataframe'].to_csv(buffer, index=False)
            elif 'raw_data' in data and isinstance(data['raw_data'], pd.DataFrame):
                data['raw_data'].to_csv(buffer, index=False)
            if data.get('by_factors'):
                # Append each breakdown after the raw rows.
                for factor, factor_data in data['by_factors'].items():
                    if isinstance(factor_data, pd.DataFrame):
                        csv.writer(buffer).writerow([f'# Analysis by {factor}'])
                        factor_data.to_csv(buffer, index=False)
            elif not buffer.tell():
                # Convert dict to CSV format
                flattened = self._flatten_dict(data)
                df = pd.DataFrame(list(flattened.items()), columns=['Key', 'Value'])
                df.to_csv(buffer, index=False)
        else:
            # Fallback
            df = pd.DataFrame({'Info': ['No data available for export']})
            df.to_csv(buffer, index=False)
        
        safe = io.StringIO()
        writer = csv.writer(safe)
        for row in csv.reader(io.StringIO(buffer.getvalue())):
            writer.writerow(["'" + v if v.lstrip().startswith(('=', '+', '@', '-'))
                             and not re.fullmatch(r'[+-]?[0-9]+(?:\.[0-9]+)?',v) else v for v in row])
        return safe.getvalue().encode('utf-8')
    
    def _export_to_pdf(self, data: Union[pd.DataFrame, Dict[str, Any]], filename: str, include_charts: bool) -> bytes:
        """Export to PDF with formatting"""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1F77B4'),
            spaceAfter=30
        )
        story.append(Paragraph("Financial Analysis Report", title_style))
        story.append(Spacer(1, 12))
        
        # Date
        story.append(Paragraph(f"Generated on: {datetime.now().strftime('%B %d, %Y')}", styles['Normal']))
        story.append(Spacer(1, 12))
        
        if isinstance(data, dict):
            # Summary section
            if 'summary' in data and data['summary']:
                story.append(Paragraph("Executive Summary", styles['Heading2']))
                summary_data = []
                for key, value in data['summary'].items():
                    if isinstance(value, (int, float)):
                        value = f"{value:,.2f}"
                    summary_data.append([key.replace('_', ' ').title(), "N/A" if value is None else str(value)])
                
                if summary_data:
                    summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
                    summary_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
                        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                        ('GRID', (0, 0), (-1, -1), 1, colors.white)
                    ]))
                    story.append(summary_table)
                    story.append(Spacer(1, 20))
            
            # Insights section
            if 'insights' in data and data['insights']:
                story.append(Paragraph("Key Insights", styles['Heading2']))
                for insight in data['insights']:
                    story.append(Paragraph(f"• {escape(str(insight))}", styles['Normal']))
                story.append(Spacer(1, 20))
            
            # Data tables
            if 'by_factors' in data:
                for factor, factor_data in data['by_factors'].items():
                    if isinstance(factor_data, pd.DataFrame) and not factor_data.empty:
                        # Only add page break if we already have content
                        if len(story) > 4:
                            story.append(PageBreak())
                        
                        story.append(Paragraph(f"Analysis by {escape(str(factor))}", styles['Heading2']))
                        
                        # Convert dataframe to table
                        story.append(Paragraph(f"Showing {min(20, len(factor_data))} of {len(factor_data)} rows", styles['Normal']))
                        table_data = [factor_data.columns.tolist()] + factor_data.head(20).values.tolist()
                        
                        # Limit columns for PDF width
                        if len(table_data[0]) > 6:
                            table_data = [row[:6] for row in table_data]
                        
                        # Format numeric values
                        for i in range(1, len(table_data)):
                            for j in range(len(table_data[i])):
                                if isinstance(table_data[i][j], (int, float)):
                                    table_data[i][j] = f"{table_data[i][j]:,.2f}"
                                elif pd.isna(table_data[i][j]):
                                    table_data[i][j] = ""
                        
                        t = Table(table_data)
                        t.setStyle(TableStyle([
                            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                            ('FONTSIZE', (0, 0), (-1, 0), 12),
                            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                            ('GRID', (0, 0), (-1, -1), 1, colors.black)
                        ]))
                        story.append(t)
                        story.append(Spacer(1, 20))
        
        elif isinstance(data, pd.DataFrame) and not data.empty:
            # Single dataframe export
            story.append(Paragraph(f"Showing {min(50, len(data))} of {len(data)} rows", styles['Normal']))
            table_data = [data.columns.tolist()] + data.head(50).values.tolist()
            
            # Limit columns
            if len(table_data[0]) > 8:
                table_data = [row[:8] for row in table_data]
            
            # Format values
            for i in range(1, len(table_data)):
                for j in range(len(table_data[i])):
                    if isinstance(table_data[i][j], (int, float)):
                        table_data[i][j] = f"{table_data[i][j]:,.2f}"
                    elif pd.isna(table_data[i][j]):
                        table_data[i][j] = ""
            
            t = Table(table_data)
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(t)
        
        # If no content was added, add a message
        if len(story) < 4:
            story.append(Paragraph("No data available for export.", styles['Normal']))
        
        # Build PDF
        try:
            doc.build(story)
        except Exception as e:
            logger.error(f"PDF generation error: {e}")
            # Try simpler version
            story = [
                Paragraph("Financial Analysis Report", styles['Heading1']),
                Paragraph(f"Generated on: {datetime.now().strftime('%B %d, %Y')}", styles['Normal']),
                Paragraph("Export data is not available or too complex for PDF format.", styles['Normal'])
            ]
            doc.build(story)
        
        buffer.seek(0)
        return buffer.getvalue()
    
    def _export_to_json(self, data: Union[pd.DataFrame, Dict[str, Any]], filename: str) -> bytes:
        """Export to JSON"""
        if isinstance(data, pd.DataFrame):
            json_data = data.to_json(orient='records', date_format='iso')
        else:
            # Handle complex objects in dictionary
            json_data = json.dumps(data, default=self._json_serializer, indent=2)
        
        return json_data.encode('utf-8')
    
    def _json_serializer(self, obj):
        """JSON serializer for complex objects"""
        if isinstance(obj, pd.DataFrame):
            return json.loads(obj.to_json(orient='records', date_format='iso'))
        elif isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, go.Figure):
            return obj.to_json()
        else:
            return str(obj)
    
    def _export_to_html(self, data: Union[pd.DataFrame, Dict[str, Any]], filename: str, include_charts: bool) -> bytes:
        """Export to HTML with styling"""
        html_parts = []
        
        # HTML header
        html_parts.append("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Financial Analysis Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
                .container { max-width: 1200px; margin: 0 auto; background-color: white; padding: 20px; box-shadow: 0 0 10px rgba(0,0,0,0.1); }
                h1 { color: #1f77b4; }
                h2 { color: #333; margin-top: 30px; }
                table { border-collapse: collapse; width: 100%; margin: 20px 0; }
                th { background-color: #1f77b4; color: white; padding: 10px; text-align: left; }
                td { border: 1px solid #ddd; padding: 8px; }
                tr:nth-child(even) { background-color: #f2f2f2; }
                .metric { display: inline-block; margin: 10px; padding: 15px; background-color: #f0f0f0; border-radius: 5px; }
                .metric-value { font-size: 24px; font-weight: bold; color: #1f77b4; }
                .metric-label { color: #666; }
                .insight { padding: 10px; margin: 5px 0; background-color: #e8f4f8; border-left: 4px solid #1f77b4; }
                .chart-container { margin: 20px 0; }
            </style>
        </head>
        <body>
        <div class="container">
        """)
        
        # Title and date
        html_parts.append(f"<h1>Financial Analysis Report</h1>")
        html_parts.append(f"<p>Generated on: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>")
        
        if isinstance(data, dict):
            # Summary section
            if 'summary' in data:
                html_parts.append("<h2>Executive Summary</h2>")
                html_parts.append('<div class="metrics">')
                for key, value in data['summary'].items():
                    if isinstance(value, (int, float)):
                        formatted_value = f"{value:,.2f}"
                        if 'percent' in key or 'margin' in key or 'ratio' in key:
                            formatted_value = f"{value:.1f}%"
                        elif 'revenue' in key or 'expense' in key or 'profit' in key:
                            formatted_value = f"${value:,.2f}"
                    else:
                        formatted_value = str(value)
                    
                    html_parts.append(f'''
                    <div class="metric">
                        <div class="metric-value">{escape(formatted_value)}</div>
                        <div class="metric-label">{key.replace('_', ' ').title()}</div>
                    </div>
                    ''')
                html_parts.append('</div>')
            
            # Insights
            if 'insights' in data:
                html_parts.append("<h2>Key Insights</h2>")
                for insight in data['insights']:
                    html_parts.append(f'<div class="insight">{escape(str(insight))}</div>')
            
            # Data tables
            if 'by_factors' in data:
                for factor, factor_data in data['by_factors'].items():
                    if isinstance(factor_data, pd.DataFrame):
                        html_parts.append(f"<h2>Analysis by {escape(str(factor))}</h2>")
                        html_parts.append(factor_data.to_html(classes='data-table', index=False))
            
            # Charts
            if include_charts and 'visualizations' in data:
                html_parts.append("<h2>Visualizations</h2>")
                for viz in data['visualizations']:
                    if 'figure' in viz:
                        html_parts.append('<div class="chart-container">')
                        html_parts.append(viz['figure'].to_html(include_plotlyjs='cdn'))
                        html_parts.append('</div>')
        
        elif isinstance(data, pd.DataFrame):
            html_parts.append("<h2>Data</h2>")
            html_parts.append(data.to_html(classes='data-table', index=False))
        
        # HTML footer
        html_parts.append("""
        </div>
        </body>
        </html>
        """)
        
        return ''.join(html_parts).encode('utf-8')
    
    def _flatten_dict(self, d: Dict, parent_key: str = '', sep: str = '_') -> Dict:
        """Flatten nested dictionary"""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, pd.DataFrame):
                items.append((new_key, f"DataFrame({v.shape[0]} rows, {v.shape[1]} cols)"))
            elif isinstance(v, list):
                items.append((new_key, ', '.join(map(str, v[:5])) + ('...' if len(v) > 5 else '')))
            else:
                items.append((new_key, v))
        return dict(items)
    
    def create_export_summary(self, data: Union[pd.DataFrame, Dict[str, Any]], format: str) -> Dict[str, Any]:
        """Create a summary of what will be exported"""
        summary = {
            "format": format,
            "timestamp": datetime.now().isoformat(),
            "content": {}
        }
        
        if isinstance(data, pd.DataFrame):
            summary["content"]["type"] = "dataframe"
            summary["content"]["rows"] = len(data)
            summary["content"]["columns"] = len(data.columns)
            summary["content"]["column_names"] = data.columns.tolist()
            summary["content"]["memory_size"] = data.memory_usage(deep=True).sum() / 1024 / 1024  # MB
        
        elif isinstance(data, dict):
            summary["content"]["type"] = "analysis_results"
            summary["content"]["sections"] = list(data.keys())
            
            if 'dataframe' in data and isinstance(data['dataframe'], pd.DataFrame):
                summary["content"]["main_data_shape"] = data['dataframe'].shape
            
            if 'by_factors' in data:
                summary["content"]["factors_analyzed"] = list(data['by_factors'].keys())
            
            if 'insights' in data:
                summary["content"]["insights_count"] = len(data['insights'])
        
        return summary
