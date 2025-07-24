import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
import logging
from datetime import datetime
import re

logger = logging.getLogger(__name__)

class EnhancedDataProcessor:
    """Enhanced data processor for complex financial data structures"""
    
    def __init__(self):
        # Common financial keywords for auto-detection
        self.financial_keywords = {
            'revenue': ['revenue', 'income', 'sales', 'turnover', 'receipts', 'earnings', 'proceeds'],
            'expense': ['expense', 'cost', 'expenditure', 'payment', 'outgoing', 'charges', 'fees'],
            'profit': ['profit', 'gain', 'margin', 'ebitda', 'ebit', 'net income', 'gross profit'],
            'assets': ['asset', 'property', 'investment', 'inventory', 'receivable', 'cash'],
            'liabilities': ['liability', 'debt', 'payable', 'loan', 'obligation'],
            'cash_flow': ['cash flow', 'operating activities', 'investing activities', 'financing activities'],
            'date': ['date', 'period', 'month', 'year', 'quarter', 'q1', 'q2', 'q3', 'q4']
        }
        
        # We'll initialize the analyzer when needed to avoid circular imports
        self.universal_analyzer = None
    
    def process_financial_file(self, file_content, filename: str) -> Dict[str, Any]:
        """
        Process financial file with intelligent header detection
        """
        try:
            # Read file with multiple strategies
            df = self._read_file_intelligently(file_content, filename)
            
            # Initialize analyzer if not already done
            if self.universal_analyzer is None:
                try:
                    from services.universal_financial_analyzer import UniversalFinancialAnalyzer
                    self.universal_analyzer = UniversalFinancialAnalyzer()
                except ImportError:
                    # Fallback to basic processing if universal analyzer not available
                    return self._basic_process(df, filename)
            
            # Use universal analyzer for comprehensive analysis
            analysis_results = self.universal_analyzer.analyze_financial_data(df)
            
            # Add file-specific metadata
            analysis_results['filename'] = filename
            analysis_results['upload_time'] = datetime.now().isoformat()
            
            # Generate processing summary
            if analysis_results['success']:
                analysis_results['processing_summary'] = self._create_processing_summary(
                    df, 
                    analysis_results
                )
            
            return analysis_results
            
        except Exception as e:
            logger.error(f"Error processing financial file: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "filename": filename
            }
    
    def _basic_process(self, df: pd.DataFrame, filename: str) -> Dict[str, Any]:
        """Basic processing fallback when universal analyzer is not available"""
        return {
            "success": True,
            "filename": filename,
            "data_preview": df,
            "data_shape": df.shape,
            "statement_type": "unknown",
            "time_periods": [],
            "structure": {
                "value_columns": df.select_dtypes(include=['number']).columns.tolist(),
                "label_columns": df.select_dtypes(include=['object']).columns.tolist()
            },
            "insights": ["Basic processing completed. Universal analyzer not available."],
            "recommendations": ["Consider checking that all required modules are installed."],
            "processing_summary": {
                "total_rows": len(df),
                "total_columns": len(df.columns),
                "data_quality": self._assess_data_quality(df)
            }
        }
    
    def _read_file_intelligently(self, file_content, filename: str) -> pd.DataFrame:
        """Read file with multiple strategies to handle various formats"""
        
        if filename.endswith('.csv'):
            # Try different delimiters
            for delimiter in [',', ';', '\t', '|']:
                try:
                    file_content.seek(0)
                    df = pd.read_csv(file_content, delimiter=delimiter)
                    if len(df.columns) > 1:  # Valid delimiter found
                        return df
                except:
                    continue
                    
        elif filename.endswith(('.xlsx', '.xls')):
            # Try reading with different header rows
            for header_row in [0, 1, 2, None]:
                try:
                    file_content.seek(0)
                    df = pd.read_excel(file_content, header=header_row)
                    
                    # Check if this looks like valid data
                    if self._is_valid_dataframe(df):
                        return df
                except:
                    continue
            
            # Try reading all sheets
            try:
                file_content.seek(0)
                all_sheets = pd.read_excel(file_content, sheet_name=None)
                
                # Find the sheet with the most data
                best_sheet = max(all_sheets.items(), key=lambda x: len(x[1]))
                return best_sheet[1]
            except:
                pass
        
        # Default read
        file_content.seek(0)
        if filename.endswith('.csv'):
            return pd.read_csv(file_content)
        else:
            return pd.read_excel(file_content)
    
    def _is_valid_dataframe(self, df: pd.DataFrame) -> bool:
        """Check if dataframe contains valid data"""
        if df.empty or len(df.columns) < 2:
            return False
        
        # Check if more than 50% of cells have data
        non_null_ratio = df.notna().sum().sum() / (len(df) * len(df.columns))
        return non_null_ratio > 0.5
    
    def _create_processing_summary(self, df: pd.DataFrame, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Create a summary of the processing results"""
        summary = {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'statement_type': analysis_results.get('statement_type', 'unknown'),
            'time_periods_found': len(analysis_results.get('time_periods', [])),
            'data_quality': self._assess_data_quality(df),
            'key_findings': []
        }
        
        # Add statement-specific findings
        if 'cash_flow_analysis' in analysis_results:
            cf = analysis_results['cash_flow_analysis']
            if 'key_metrics' in cf and cf['key_metrics']:
                latest_period = list(cf['key_metrics'].keys())[-1]
                latest_metrics = cf['key_metrics'][latest_period]
                if 'operating_cash_flow' in latest_metrics:
                    summary['key_findings'].append(
                        f"Operating Cash Flow ({latest_period}): {latest_metrics['operating_cash_flow']:,.2f}"
                    )
                if 'free_cash_flow' in latest_metrics:
                    summary['key_findings'].append(
                        f"Free Cash Flow ({latest_period}): {latest_metrics['free_cash_flow']:,.2f}"
                    )
        
        elif 'balance_sheet_analysis' in analysis_results:
            bs = analysis_results['balance_sheet_analysis']
            if 'ratios' in bs and bs['ratios']:
                latest_period = list(bs['ratios'].keys())[-1]
                latest_ratios = bs['ratios'][latest_period]
                if 'current_ratio' in latest_ratios:
                    summary['key_findings'].append(
                        f"Current Ratio ({latest_period}): {latest_ratios['current_ratio']:.2f}"
                    )
                if 'debt_to_equity' in latest_ratios:
                    summary['key_findings'].append(
                        f"Debt to Equity ({latest_period}): {latest_ratios['debt_to_equity']:.2f}"
                    )
        
        elif 'income_statement_analysis' in analysis_results:
            is_analysis = analysis_results['income_statement_analysis']
            if 'profitability_metrics' in is_analysis and is_analysis['profitability_metrics']:
                latest_period = list(is_analysis['profitability_metrics'].keys())[-1]
                latest_metrics = is_analysis['profitability_metrics'][latest_period]
                for metric, value in latest_metrics.items():
                    summary['key_findings'].append(
                        f"{metric.replace('_', ' ').title()} ({latest_period}): {value:.1f}%"
                    )
        
        return summary
    
    def _assess_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Assess the quality of the data"""
        total_cells = len(df) * len(df.columns)
        non_null_cells = df.notna().sum().sum()
        
        quality = {
            'completeness': (non_null_cells / total_cells * 100) if total_cells > 0 else 0,
            'missing_values': df.isnull().sum().to_dict(),
            'duplicate_rows': df.duplicated().sum(),
            'numeric_columns': len(df.select_dtypes(include=['number']).columns),
            'text_columns': len(df.select_dtypes(include=['object']).columns)
        }
        
        # Quality score
        quality['score'] = quality['completeness']
        if quality['duplicate_rows'] > 0:
            quality['score'] -= min(20, quality['duplicate_rows'] / len(df) * 100)
        
        quality['score'] = max(0, quality['score'])
        
        return quality
    
    def _detect_and_fix_headers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Intelligently detect and fix column headers"""
        
        # Strategy 1: Check if first rows might be headers
        potential_headers = []
        for i in range(min(5, len(df))):
            row = df.iloc[i]
            # Check if row contains mostly strings and no numbers
            string_count = sum(isinstance(val, str) and not self._is_numeric_string(str(val)) 
                             for val in row if pd.notna(val))
            if string_count >= len(row) * 0.7:
                potential_headers.append(i)
        
        # Use the most descriptive header row
        if potential_headers:
            best_header_row = self._find_best_header_row(df, potential_headers)
            if best_header_row > 0:
                # Set new headers
                new_headers = df.iloc[best_header_row].fillna('')
                df.columns = [str(h) if h else f'Column_{i}' for i, h in enumerate(new_headers)]
                df = df.iloc[best_header_row + 1:].reset_index(drop=True)
        
        # Strategy 2: Clean existing headers
        df.columns = [self._clean_header_name(str(col)) for col in df.columns]
        
        # Strategy 3: Detect multi-level headers (common in financial statements)
        if self._has_multilevel_headers(df):
            df = self._handle_multilevel_headers(df)
        
        return df
    
    def _is_numeric_string(self, s: str) -> bool:
        """Check if string represents a number"""
        try:
            float(s.replace(',', '').replace('$', '').replace('%', ''))
            return True
        except:
            return False
    
    def _find_best_header_row(self, df: pd.DataFrame, potential_rows: List[int]) -> int:
        """Find the most descriptive header row"""
        best_row = 0
        best_score = 0
        
        for row_idx in potential_rows:
            row = df.iloc[row_idx]
            score = 0
            
            # Score based on financial keywords
            for val in row:
                if pd.notna(val):
                    val_str = str(val).lower()
                    for category, keywords in self.financial_keywords.items():
                        if any(keyword in val_str for keyword in keywords):
                            score += 2
                    
                    # Bonus for common header patterns
                    if any(pattern in val_str for pattern in ['total', 'sub', 'net', 'gross']):
                        score += 1
            
            if score > best_score:
                best_score = score
                best_row = row_idx
        
        return best_row
    
    def _clean_header_name(self, header: str) -> str:
        """Clean and standardize header names"""
        # Remove special characters but keep important ones
        header = re.sub(r'[^\w\s\-\(\)%$]', ' ', header)
        # Remove extra spaces
        header = ' '.join(header.split())
        # Remove trailing numbers in parentheses (often year indicators)
        header = re.sub(r'\s*\(\d+\)\s*$', '', header)
        
        return header.strip()
    
    def _has_multilevel_headers(self, df: pd.DataFrame) -> bool:
        """Check if dataframe has multi-level headers"""
        # Check if multiple rows at the top have mostly string values
        if len(df) < 3:
            return False
        
        string_rows = 0
        for i in range(min(3, len(df))):
            string_count = sum(isinstance(val, str) for val in df.iloc[i] if pd.notna(val))
            if string_count >= len(df.columns) * 0.7:
                string_rows += 1
        
        return string_rows >= 2
    
    def _handle_multilevel_headers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle multi-level headers common in financial statements"""
        # Combine first two rows as headers
        if len(df) >= 2:
            header1 = df.iloc[0].fillna('')
            header2 = df.iloc[1].fillna('')
            
            new_headers = []
            for h1, h2 in zip(header1, header2):
                if h1 and h2:
                    new_headers.append(f"{h1} - {h2}")
                elif h1:
                    new_headers.append(str(h1))
                elif h2:
                    new_headers.append(str(h2))
                else:
                    new_headers.append('')
            
            df.columns = new_headers
            df = df.iloc[2:].reset_index(drop=True)
        
        return df
    
    def _identify_financial_structure(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Identify the structure of financial data"""
        structure = {
            'type': 'unknown',
            'orientation': 'unknown',
            'time_columns': [],
            'category_columns': [],
            'value_columns': [],
            'total_rows': [],
            'subtotal_rows': []
        }
        
        # Check orientation (time in columns vs rows)
        time_in_columns = self._detect_time_in_columns(df)
        time_in_rows = self._detect_time_in_rows(df)
        
        if time_in_columns:
            structure['orientation'] = 'time_in_columns'
            structure['time_columns'] = time_in_columns
        elif time_in_rows:
            structure['orientation'] = 'time_in_rows'
        
        # Identify value columns
        for col in df.columns:
            if self._is_value_column(df[col]):
                structure['value_columns'].append(col)
            elif self._is_category_column(df[col]):
                structure['category_columns'].append(col)
        
        # Identify total/subtotal rows
        structure['total_rows'] = self._find_total_rows(df)
        
        # Determine financial statement type
        structure['type'] = self._determine_statement_type(df)
        
        return structure
    
    def _detect_time_in_columns(self, df: pd.DataFrame) -> List[str]:
        """Detect if column headers represent time periods"""
        time_columns = []
        
        for col in df.columns:
            col_str = str(col).lower()
            # Check for year patterns (2020, 2021, etc.)
            if re.search(r'\b20\d{2}\b', col_str):
                time_columns.append(col)
            # Check for quarter patterns (Q1, Q2, etc.)
            elif re.search(r'\bq[1-4]\b', col_str):
                time_columns.append(col)
            # Check for month patterns
            elif any(month in col_str for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                     'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                time_columns.append(col)
            # Check for date patterns
            elif re.search(r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', col_str):
                time_columns.append(col)
        
        return time_columns
    
    def _detect_time_in_rows(self, df: pd.DataFrame) -> bool:
        """Detect if rows represent time periods"""
        if df.empty:
            return False
        
        # Check first column for time patterns
        first_col = df.iloc[:, 0].astype(str)
        time_pattern_count = sum(
            bool(re.search(r'\b20\d{2}\b|\bq[1-4]\b|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', val.lower()))
            for val in first_col
        )
        
        return time_pattern_count >= len(df) * 0.3
    
    def _is_value_column(self, series: pd.Series) -> bool:
        """Check if column contains numeric values"""
        if series.dtype in ['float64', 'int64']:
            return True
        
        # Try to convert to numeric
        try:
            numeric_series = pd.to_numeric(series.astype(str).str.replace(',', '').str.replace('$', ''), errors='coerce')
            non_null_ratio = numeric_series.notna().sum() / len(series)
            return non_null_ratio > 0.5
        except:
            return False
    
    def _is_category_column(self, series: pd.Series) -> bool:
        """Check if column contains category labels"""
        if series.dtype == 'object':
            # Check if it has repeated values (categories)
            unique_ratio = len(series.unique()) / len(series)
            return unique_ratio < 0.8
        return False
    
    def _find_total_rows(self, df: pd.DataFrame) -> List[int]:
        """Find rows that represent totals or subtotals"""
        total_rows = []
        
        for idx, row in df.iterrows():
            row_str = ' '.join(str(val).lower() for val in row if pd.notna(val))
            if any(keyword in row_str for keyword in ['total', 'sum', 'net', 'gross']):
                total_rows.append(idx)
        
        return total_rows
    
    def _determine_statement_type(self, df: pd.DataFrame) -> str:
        """Determine type of financial statement"""
        # Convert all text to lowercase for searching
        all_text = ' '.join(df.astype(str).values.flatten()).lower()
        
        # Check for P&L indicators
        pl_keywords = ['revenue', 'income', 'expense', 'profit', 'loss', 'ebitda', 'operating income']
        pl_score = sum(keyword in all_text for keyword in pl_keywords)
        
        # Check for Balance Sheet indicators
        bs_keywords = ['assets', 'liabilities', 'equity', 'current assets', 'fixed assets']
        bs_score = sum(keyword in all_text for keyword in bs_keywords)
        
        # Check for Cash Flow indicators
        cf_keywords = ['cash flow', 'operating activities', 'investing activities', 'financing activities']
        cf_score = sum(keyword in all_text for keyword in cf_keywords)
        
        if pl_score >= bs_score and pl_score >= cf_score:
            return 'profit_loss'
        elif bs_score >= cf_score:
            return 'balance_sheet'
        elif cf_score > 0:
            return 'cash_flow'
        else:
            return 'general_financial'
    
    def _transform_financial_data(self, df: pd.DataFrame, structure: Dict[str, Any]) -> pd.DataFrame:
        """Transform data based on identified structure"""
        
        if structure['orientation'] == 'time_in_columns':
            # Pivot data to have time in rows
            return self._pivot_time_columns(df, structure)
        elif structure['orientation'] == 'time_in_rows':
            # Data is already in good format
            return df.copy()
        else:
            # Return as is
            return df.copy()
    
    def _pivot_time_columns(self, df: pd.DataFrame, structure: Dict[str, Any]) -> pd.DataFrame:
        """Pivot data when time periods are in columns"""
        # Identify the category column (usually first non-time column)
        id_cols = [col for col in df.columns if col not in structure['time_columns']]
        
        if not id_cols:
            return df
        
        # Melt the dataframe
        melted = pd.melt(
            df,
            id_vars=id_cols,
            value_vars=structure['time_columns'],
            var_name='Period',
            value_name='Value'
        )
        
        # Clean up the melted data
        melted['Value'] = pd.to_numeric(
            melted['Value'].astype(str).str.replace(',', '').str.replace('$', ''),
            errors='coerce'
        )
        
        return melted
    
    def _prepare_for_analysis(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare data for financial analysis"""
        analysis_data = {
            'clean_data': df,
            'metrics': {},
            'time_series': None,
            'categories': {},
            'recommendations': []
        }
        
        # Extract metrics based on statement type
        if structure['type'] == 'profit_loss':
            analysis_data['metrics'] = self._extract_pl_metrics(df)
            analysis_data['recommendations'].append(
                "Detected Profit & Loss statement. You can analyze revenue trends, expense categories, and profitability."
            )
        elif structure['type'] == 'balance_sheet':
            analysis_data['metrics'] = self._extract_bs_metrics(df)
            analysis_data['recommendations'].append(
                "Detected Balance Sheet. You can analyze asset composition, liability structure, and financial ratios."
            )
        
        # Prepare time series if available
        if 'Period' in df.columns or structure['time_columns']:
            analysis_data['time_series'] = self._prepare_time_series(df, structure)
        
        return analysis_data
    
    def _extract_pl_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Extract P&L specific metrics"""
        metrics = {}
        
        # Try to identify revenue and expense rows
        revenue_keywords = ['revenue', 'income', 'sales', 'turnover']
        expense_keywords = ['expense', 'cost', 'expenditure']
        
        for col in df.select_dtypes(include=['number']).columns:
            col_sum = df[col].sum()
            metrics[f'{col}_total'] = col_sum
        
        return metrics
    
    def _extract_bs_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Extract Balance Sheet specific metrics"""
        metrics = {}
        
        # Similar logic for balance sheet metrics
        return metrics
    
    def _prepare_time_series(self, df: pd.DataFrame, structure: Dict[str, Any]) -> pd.DataFrame:
        """Prepare time series data for analysis"""
        # Implementation depends on data structure
        return df
    
    def _extract_metadata(self, original_df: pd.DataFrame, processed_df: pd.DataFrame) -> Dict[str, Any]:
        """Extract metadata about the financial data"""
        return {
            'original_shape': original_df.shape,
            'processed_shape': processed_df.shape,
            'columns': list(processed_df.columns),
            'numeric_columns': list(processed_df.select_dtypes(include=['number']).columns),
            'detected_periods': self._extract_periods(processed_df),
            'data_quality_score': self._calculate_quality_score(processed_df)
        }
    
    def _extract_periods(self, df: pd.DataFrame) -> List[str]:
        """Extract time periods from data"""
        periods = []
        
        # Look for period column
        if 'Period' in df.columns:
            periods = df['Period'].unique().tolist()
        
        # Look in all columns for time patterns
        for col in df.columns:
            if re.search(r'\b20\d{2}\b', str(col)):
                periods.append(str(col))
        
        return sorted(list(set(periods)))
    
    def _calculate_quality_score(self, df: pd.DataFrame) -> float:
        """Calculate data quality score"""
        score = 100.0
        
        # Penalize for missing values
        missing_ratio = df.isnull().sum().sum() / (len(df) * len(df.columns))
        score -= missing_ratio * 50
        
        # Penalize for too many string columns in numeric data
        string_columns = len(df.select_dtypes(include=['object']).columns)
        total_columns = len(df.columns)
        if total_columns > 0:
            string_ratio = string_columns / total_columns
            if string_ratio > 0.7:
                score -= 20
        
        return max(0, score)