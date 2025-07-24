import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import re
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class IntegratedFinancialProcessor:
    """
    All-in-one financial data processor that handles any financial statement format
    Combines enhanced processing with universal analysis capabilities
    """
    
    def __init__(self):
        # Financial patterns for detection
        self.financial_patterns = {
            'revenue': ['revenue', 'sales', 'income', 'turnover', 'receipts', 'earnings'],
            'expense': ['expense', 'cost', 'expenditure', 'charges', 'fees', 'depreciation'],
            'profit': ['profit', 'earnings', 'ebitda', 'ebit', 'margin', 'gain', 'loss'],
            'assets': ['asset', 'receivable', 'inventory', 'cash', 'investment', 'property'],
            'liabilities': ['liability', 'payable', 'debt', 'loan', 'borrowing', 'obligation'],
            'equity': ['equity', 'capital', 'retained earnings', 'reserves', 'shareholder'],
            'operating_cf': ['operating activities', 'cash flow from operating', 'net profit'],
            'investing_cf': ['investing activities', 'purchase of property', 'acquisition'],
            'financing_cf': ['financing activities', 'dividend', 'loan', 'repayment']
        }
        
        # Time patterns
        self.time_patterns = {
            'year': r'\b(19|20)\d{2}\b',
            'quarter': r'\b[Qq][1-4]\b|\b[1-4][Qq]\b',
            'month': r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b',
            'date': r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}'
        }
    
    def process_file(self, file_content, filename: str) -> Dict[str, Any]:
        """Main entry point for processing financial files"""
        try:
            # Step 1: Read the file
            df = self._read_file_intelligently(file_content, filename)
            logger.info(f"Successfully read file: {filename}, shape: {df.shape}")
            
            # Step 2: Clean and prepare data
            df = self._prepare_data(df)
            
            # Step 3: Detect structure and type
            structure = self._detect_structure(df)
            logger.info(f"Detected statement type: {structure['statement_type']}")
            
            # Step 4: Perform analysis
            analysis_results = self._perform_analysis(df, structure)
            
            # Step 5: Generate insights
            insights = self._generate_insights(analysis_results, structure)
            
            # Step 6: Create recommendations
            recommendations = self._generate_recommendations(structure, analysis_results)
            
            # Compile results
            return {
                'success': True,
                'filename': filename,
                'upload_time': datetime.now().isoformat(),
                'data_shape': df.shape,
                'data_preview': df.head(20),
                'statement_type': structure['statement_type'],
                'time_periods': structure['time_periods'],
                'structure': structure,
                'analysis': analysis_results,
                'insights': insights,
                'recommendations': recommendations,
                'data_quality': self._assess_data_quality(df)
            }
            
        except Exception as e:
            logger.error(f"Error processing file {filename}: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                'success': False,
                'filename': filename,
                'error': str(e),
                'error_details': traceback.format_exc()
            }
    
    def _read_file_intelligently(self, file_content, filename: str) -> pd.DataFrame:
        """Read file with multiple strategies"""
        file_content.seek(0)
        
        if filename.endswith('.csv'):
            # Try different delimiters
            for delimiter in [',', ';', '\t', '|']:
                try:
                    file_content.seek(0)
                    df = pd.read_csv(file_content, delimiter=delimiter)
                    if len(df.columns) > 1:
                        return df
                except:
                    continue
            # Default CSV read
            file_content.seek(0)
            return pd.read_csv(file_content)
            
        else:  # Excel files
            try:
                # Try with pandas default
                file_content.seek(0)
                df = pd.read_excel(file_content)
                if not df.empty:
                    return df
            except:
                pass
            
            # Try different header rows
            for header in [0, 1, 2, None]:
                try:
                    file_content.seek(0)
                    df = pd.read_excel(file_content, header=header)
                    if not df.empty and len(df.columns) > 1:
                        return df
                except:
                    continue
            
            # Last resort - read without header
            file_content.seek(0)
            return pd.read_excel(file_content, header=None)
    
    def _prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and prepare the dataframe"""
        try:
            # Check if dataframe is empty
            if df.empty:
                logger.warning("Empty dataframe received")
                return df
            
            # Remove empty rows and columns
            df = df.dropna(how='all').dropna(how='all', axis=1)
            
            # Check again if dataframe is empty after cleaning
            if df.empty:
                logger.warning("Dataframe is empty after removing null rows/columns")
                return df
            
            # Fix headers if needed
            df = self._fix_headers(df)
            
            # Convert numeric columns
            for col in df.columns:
                if df[col].dtype == 'object':
                    # Try to convert to numeric
                    try:
                        # Remove common formatting
                        cleaned = df[col].astype(str).str.replace(',', '').str.replace('
    
    def _fix_headers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Fix headers intelligently"""
        try:
            # Check if dataframe is empty
            if df.empty:
                logger.warning("Empty dataframe provided")
                return df
            
            # Check if first rows might be headers
            rows_to_check = min(3, len(df))
            
            for i in range(rows_to_check):
                try:
                    row = df.iloc[i]
                    # Count non-numeric values
                    non_numeric = 0
                    for val in row:
                        if pd.notna(val) and not self._is_numeric(str(val)):
                            non_numeric += 1
                    
                    # If mostly non-numeric, use as header
                    if non_numeric > len(row) * 0.6:
                        new_headers = []
                        for j, val in enumerate(row):
                            if pd.notna(val) and str(val).strip():
                                new_headers.append(str(val).strip())
                            else:
                                new_headers.append(f'Column_{j}')
                        
                        df.columns = new_headers
                        # Only drop rows if we have more data
                        if len(df) > i + 1:
                            df = df.iloc[i+1:].reset_index(drop=True)
                        break
                except Exception as e:
                    logger.debug(f"Error checking row {i} for headers: {e}")
                    continue
            
            # Clean column names
            df.columns = [str(col).strip() for col in df.columns]
            
        except Exception as e:
            logger.error(f"Error in _fix_headers: {e}")
        
        return df
    
    def _is_numeric(self, value: str) -> bool:
        """Check if string value is numeric"""
        try:
            float(value.replace(',', '').replace('$', '').replace('%', ''))
            return True
        except:
            return False
    
    def _detect_structure(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect the structure and type of financial statement"""
        structure = {
            'statement_type': 'unknown',
            'time_periods': [],
            'time_orientation': 'unknown',
            'value_columns': [],
            'label_columns': [],
            'key_items': {}
        }
        
        # Detect statement type by scanning all text
        all_text = ' '.join(df.astype(str).values.flatten()).lower()
        
        # Score each type
        cash_flow_score = sum(1 for pattern in ['operating activities', 'investing activities', 
                                               'financing activities', 'cash flow'] if pattern in all_text)
        balance_sheet_score = sum(1 for pattern in ['assets', 'liabilities', 'equity', 
                                                   'balance sheet'] if pattern in all_text)
        income_score = sum(1 for pattern in ['revenue', 'expense', 'profit', 'income statement', 
                                            'profit and loss', 'p&l'] if pattern in all_text)
        
        if cash_flow_score >= max(balance_sheet_score, income_score) and cash_flow_score > 0:
            structure['statement_type'] = 'cash_flow'
        elif balance_sheet_score > income_score and balance_sheet_score > 0:
            structure['statement_type'] = 'balance_sheet'
        elif income_score > 0:
            structure['statement_type'] = 'income_statement'
        
        # Detect time periods
        # Check columns first
        for col in df.columns:
            col_str = str(col)
            for pattern_name, pattern in self.time_patterns.items():
                if re.search(pattern, col_str, re.IGNORECASE):
                    structure['time_periods'].append(col_str)
                    structure['time_orientation'] = 'columns'
                    break
        
        # If no time in columns, check first column values
        if not structure['time_periods'] and len(df.columns) > 0:
            first_col = df.iloc[:, 0].astype(str)
            for val in first_col:
                for pattern_name, pattern in self.time_patterns.items():
                    if re.search(pattern, val, re.IGNORECASE):
                        structure['time_periods'].append(val)
                        structure['time_orientation'] = 'rows'
                        break
        
        # Identify column types
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                structure['value_columns'].append(col)
            else:
                structure['label_columns'].append(col)
        
        # Find key items based on statement type
        structure['key_items'] = self._find_key_items(df, structure)
        
        return structure
    
    def _find_key_items(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Find key financial items in the data"""
        key_items = {}
        
        # Get the first text column as label column
        label_col = None
        for col in df.columns:
            if df[col].dtype == 'object':
                label_col = col
                break
        
        if not label_col:
            logger.warning("No text column found for labels")
            return key_items
        
        # Define search patterns based on statement type
        if structure['statement_type'] == 'cash_flow':
            patterns = {
                'net_profit': ['net profit', 'net income'],
                'operating_cf': ['operating activities', 'cash.*operating'],
                'investing_cf': ['investing activities', 'cash.*investing'],
                'financing_cf': ['financing activities', 'cash.*financing'],
                'cash_change': ['change in cash', 'net.*cash']
            }
        elif structure['statement_type'] == 'balance_sheet':
            patterns = {
                'total_assets': ['total assets'],
                'current_assets': ['current assets'],
                'total_liabilities': ['total liabilities'],
                'current_liabilities': ['current liabilities'],
                'equity': ['equity', 'shareholders equity']
            }
        else:  # income statement
            patterns = {
                'revenue': ['revenue', 'sales', 'total income'],
                'gross_profit': ['gross profit'],
                'operating_profit': ['operating profit', 'operating income'],
                'net_profit': ['net profit', 'net income']
            }
        
        # Search for patterns - use iterrows() instead of manual indexing
        for idx, row in df.iterrows():
            try:
                # Get the label value safely
                label_value = row.get(label_col, '')
                if pd.isna(label_value):
                    continue
                    
                label = str(label_value).lower()
                
                for item_name, item_patterns in patterns.items():
                    for pattern in item_patterns:
                        if pattern in label:
                            key_items[item_name] = {
                                'row_index': idx,
                                'label': str(label_value),
                                'values': {}
                            }
                            # Get values from numeric columns
                            for val_col in structure['value_columns']:
                                if val_col in df.columns:
                                    try:
                                        key_items[item_name]['values'][val_col] = row.get(val_col, 0)
                                    except Exception as e:
                                        logger.debug(f"Could not get value for {val_col}: {e}")
                                        key_items[item_name]['values'][val_col] = 0
                            break
                            
            except Exception as e:
                logger.debug(f"Error processing row {idx}: {e}")
                continue
        
        return key_items
    
    def _perform_analysis(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Perform analysis based on statement type"""
        if structure['statement_type'] == 'cash_flow':
            return self._analyze_cash_flow(df, structure)
        elif structure['statement_type'] == 'balance_sheet':
            return self._analyze_balance_sheet(df, structure)
        elif structure['statement_type'] == 'income_statement':
            return self._analyze_income_statement(df, structure)
        else:
            return self._analyze_general(df, structure)
    
    def _analyze_cash_flow(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze cash flow statement"""
        analysis = {
            'type': 'cash_flow',
            'metrics': {},
            'trends': {}
        }
        
        key_items = structure.get('key_items', {})
        
        # Calculate metrics for each period
        for period in structure['value_columns']:
            period_metrics = {}
            
            # Operating cash flow
            if 'operating_cf' in key_items:
                period_metrics['operating_cash_flow'] = key_items['operating_cf']['values'].get(period, 0)
            
            # Free cash flow
            if 'operating_cf' in key_items and 'investing_cf' in key_items:
                operating = key_items['operating_cf']['values'].get(period, 0)
                investing = key_items['investing_cf']['values'].get(period, 0)
                # Note: investing is usually negative for capex
                period_metrics['free_cash_flow'] = operating + investing
            
            # Net change in cash
            if 'cash_change' in key_items:
                period_metrics['net_cash_change'] = key_items['cash_change']['values'].get(period, 0)
            
            analysis['metrics'][period] = period_metrics
        
        # Calculate trends if multiple periods
        if len(structure['value_columns']) > 1:
            analysis['trends'] = self._calculate_trends(analysis['metrics'])
        
        return analysis
    
    def _analyze_balance_sheet(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze balance sheet"""
        analysis = {
            'type': 'balance_sheet',
            'metrics': {},
            'ratios': {}
        }
        
        key_items = structure.get('key_items', {})
        
        # Calculate ratios for each period
        for period in structure['value_columns']:
            period_ratios = {}
            
            # Current ratio
            if 'current_assets' in key_items and 'current_liabilities' in key_items:
                ca = key_items['current_assets']['values'].get(period, 0)
                cl = key_items['current_liabilities']['values'].get(period, 0)
                if cl > 0:
                    period_ratios['current_ratio'] = ca / cl
            
            # Debt to equity
            if 'total_liabilities' in key_items and 'equity' in key_items:
                debt = key_items['total_liabilities']['values'].get(period, 0)
                equity = key_items['equity']['values'].get(period, 0)
                if equity > 0:
                    period_ratios['debt_to_equity'] = debt / equity
            
            analysis['ratios'][period] = period_ratios
        
        return analysis
    
    def _analyze_income_statement(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze income statement"""
        analysis = {
            'type': 'income_statement',
            'metrics': {},
            'margins': {}
        }
        
        key_items = structure.get('key_items', {})
        
        # Calculate margins for each period
        for period in structure['value_columns']:
            period_margins = {}
            
            # Get revenue for calculations
            revenue = 0
            if 'revenue' in key_items:
                revenue = key_items['revenue']['values'].get(period, 0)
            
            if revenue > 0:
                # Gross margin
                if 'gross_profit' in key_items:
                    gross_profit = key_items['gross_profit']['values'].get(period, 0)
                    period_margins['gross_margin'] = (gross_profit / revenue) * 100
                
                # Operating margin
                if 'operating_profit' in key_items:
                    operating_profit = key_items['operating_profit']['values'].get(period, 0)
                    period_margins['operating_margin'] = (operating_profit / revenue) * 100
                
                # Net margin
                if 'net_profit' in key_items:
                    net_profit = key_items['net_profit']['values'].get(period, 0)
                    period_margins['net_margin'] = (net_profit / revenue) * 100
            
            analysis['margins'][period] = period_margins
            
            # Store raw values too
            analysis['metrics'][period] = {
                'revenue': revenue,
                'gross_profit': key_items.get('gross_profit', {}).get('values', {}).get(period, 0),
                'operating_profit': key_items.get('operating_profit', {}).get('values', {}).get(period, 0),
                'net_profit': key_items.get('net_profit', {}).get('values', {}).get(period, 0)
            }
        
        # Calculate trends
        if len(structure['value_columns']) > 1:
            analysis['trends'] = self._calculate_trends(analysis['metrics'])
        
        return analysis
    
    def _analyze_general(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """General analysis for unidentified statements"""
        analysis = {
            'type': 'general',
            'summary_stats': {},
            'numeric_summary': {}
        }
        
        # Get summary statistics for numeric columns
        numeric_df = df[structure['value_columns']] if structure['value_columns'] else pd.DataFrame()
        if not numeric_df.empty:
            analysis['summary_stats'] = numeric_df.describe().to_dict()
        
        return analysis
    
    def _calculate_trends(self, metrics_dict: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
        """Calculate trends across periods"""
        trends = {}
        periods = list(metrics_dict.keys())
        
        if len(periods) < 2:
            return trends
        
        # Get all metric names
        metric_names = set()
        for period_metrics in metrics_dict.values():
            metric_names.update(period_metrics.keys())
        
        # Calculate trends for each metric
        for metric in metric_names:
            values = []
            for period in periods:
                values.append(metrics_dict[period].get(metric, 0))
            
            # Calculate period-over-period growth
            growth_rates = []
            for i in range(1, len(values)):
                if values[i-1] != 0:
                    growth = ((values[i] - values[i-1]) / abs(values[i-1])) * 100
                    growth_rates.append(growth)
            
            # Determine trend direction
            if growth_rates:
                avg_growth = np.mean(growth_rates)
                if avg_growth > 5:
                    direction = 'increasing'
                elif avg_growth < -5:
                    direction = 'decreasing'
                else:
                    direction = 'stable'
            else:
                direction = 'unknown'
            
            trends[metric] = {
                'values': values,
                'growth_rates': growth_rates,
                'average_growth': np.mean(growth_rates) if growth_rates else 0,
                'direction': direction
            }
        
        return trends
    
    def _generate_insights(self, analysis: Dict[str, Any], structure: Dict[str, Any]) -> List[str]:
        """Generate insights from analysis"""
        insights = []
        
        # Statement type insight
        statement_map = {
            'cash_flow': 'Cash Flow Statement',
            'balance_sheet': 'Balance Sheet',
            'income_statement': 'Income Statement',
            'unknown': 'Financial Statement'
        }
        insights.append(f"📊 Detected {statement_map.get(structure['statement_type'], 'Financial Statement')}")
        
        # Time period insights
        if structure['time_periods']:
            insights.append(f"📅 Found {len(structure['time_periods'])} time periods")
        
        # Analysis-specific insights
        if analysis.get('type') == 'cash_flow':
            # Cash flow insights
            if 'metrics' in analysis and analysis['metrics']:
                latest_period = list(analysis['metrics'].keys())[-1]
                latest_metrics = analysis['metrics'][latest_period]
                
                if 'operating_cash_flow' in latest_metrics:
                    ocf = latest_metrics['operating_cash_flow']
                    if ocf > 0:
                        insights.append(f"✅ Positive operating cash flow in {latest_period}: {ocf:,.0f}")
                    else:
                        insights.append(f"⚠️ Negative operating cash flow in {latest_period}: {ocf:,.0f}")
                
                if 'free_cash_flow' in latest_metrics:
                    fcf = latest_metrics['free_cash_flow']
                    if fcf > 0:
                        insights.append(f"💰 Positive free cash flow: {fcf:,.0f}")
            
            # Trends
            if 'trends' in analysis:
                for metric, trend in analysis['trends'].items():
                    if trend['direction'] != 'unknown':
                        insights.append(
                            f"📈 {metric.replace('_', ' ').title()}: {trend['direction']} "
                            f"({trend['average_growth']:.1f}% avg change)"
                        )
        
        elif analysis.get('type') == 'balance_sheet':
            # Balance sheet insights
            if 'ratios' in analysis and analysis['ratios']:
                latest_period = list(analysis['ratios'].keys())[-1]
                latest_ratios = analysis['ratios'][latest_period]
                
                if 'current_ratio' in latest_ratios:
                    cr = latest_ratios['current_ratio']
                    if cr >= 2:
                        insights.append(f"✅ Strong liquidity - Current Ratio: {cr:.2f}")
                    elif cr >= 1:
                        insights.append(f"📊 Adequate liquidity - Current Ratio: {cr:.2f}")
                    else:
                        insights.append(f"⚠️ Low liquidity - Current Ratio: {cr:.2f}")
                
                if 'debt_to_equity' in latest_ratios:
                    de = latest_ratios['debt_to_equity']
                    if de < 1:
                        insights.append(f"✅ Conservative leverage - D/E Ratio: {de:.2f}")
                    else:
                        insights.append(f"📊 Debt to Equity Ratio: {de:.2f}")
        
        elif analysis.get('type') == 'income_statement':
            # Income statement insights
            if 'margins' in analysis and analysis['margins']:
                latest_period = list(analysis['margins'].keys())[-1]
                latest_margins = analysis['margins'][latest_period]
                
                for margin_type, value in latest_margins.items():
                    insights.append(f"📊 {margin_type.replace('_', ' ').title()}: {value:.1f}%")
            
            # Revenue trends
            if 'trends' in analysis and 'revenue' in analysis['trends']:
                revenue_trend = analysis['trends']['revenue']
                if revenue_trend['direction'] == 'increasing':
                    insights.append(f"📈 Revenue growing at {revenue_trend['average_growth']:.1f}% average")
                elif revenue_trend['direction'] == 'decreasing':
                    insights.append(f"📉 Revenue declining at {revenue_trend['average_growth']:.1f}% average")
        
        return insights
    
    def _generate_recommendations(self, structure: Dict[str, Any], analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        if structure['statement_type'] == 'cash_flow':
            recommendations.extend([
                "1. Monitor operating cash flow trends - ensure it remains positive",
                "2. Analyze free cash flow for investment capacity",
                "3. Review working capital changes for efficiency improvements",
                "4. Compare cash flow to reported profits for quality of earnings",
                "5. Track cash conversion cycle metrics"
            ])
            
            # Specific recommendations based on analysis
            if 'metrics' in analysis and analysis['metrics']:
                latest_metrics = list(analysis['metrics'].values())[-1]
                if latest_metrics.get('operating_cash_flow', 0) < 0:
                    recommendations.insert(0, "⚠️ URGENT: Address negative operating cash flow")
        
        elif structure['statement_type'] == 'balance_sheet':
            recommendations.extend([
                "1. Maintain current ratio above 1.5 for healthy liquidity",
                "2. Monitor debt-to-equity ratio trends",
                "3. Analyze working capital efficiency",
                "4. Review asset utilization metrics",
                "5. Track return on assets (ROA) and return on equity (ROE)"
            ])
            
            # Specific recommendations based on ratios
            if 'ratios' in analysis and analysis['ratios']:
                latest_ratios = list(analysis['ratios'].values())[-1]
                if latest_ratios.get('current_ratio', 1) < 1:
                    recommendations.insert(0, "⚠️ URGENT: Improve liquidity position")
        
        elif structure['statement_type'] == 'income_statement':
            recommendations.extend([
                "1. Focus on gross margin improvement opportunities",
                "2. Analyze operating expenses for cost reduction",
                "3. Compare margins to industry benchmarks",
                "4. Track customer acquisition costs vs lifetime value",
                "5. Monitor revenue mix and concentration"
            ])
            
            # Specific recommendations based on margins
            if 'margins' in analysis and analysis['margins']:
                latest_margins = list(analysis['margins'].values())[-1]
                if latest_margins.get('net_margin', 0) < 5:
                    recommendations.insert(0, "⚠️ Focus on profitability improvement")
        
        else:
            recommendations.extend([
                "1. Identify the type of financial statement for specific analysis",
                "2. Ensure time periods are clearly labeled",
                "3. Verify all numeric values are properly formatted",
                "4. Consider adding more context or labels to the data",
                "5. Review data quality and completeness"
            ])
        
        # Data quality recommendations
        if len(structure['time_periods']) < 3:
            recommendations.append("📊 Include more time periods for better trend analysis")
        
        return recommendations
    
    def _assess_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Assess data quality"""
        total_cells = len(df) * len(df.columns)
        non_null_cells = df.notna().sum().sum()
        
        quality = {
            'completeness': (non_null_cells / total_cells * 100) if total_cells > 0 else 0,
            'missing_values_by_column': df.isnull().sum().to_dict(),
            'duplicate_rows': int(df.duplicated().sum()),
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'numeric_columns': len(df.select_dtypes(include=['number']).columns),
            'text_columns': len(df.select_dtypes(include=['object']).columns)
        }
        
        # Calculate quality score
        score = quality['completeness']
        if quality['duplicate_rows'] > 0:
            score -= min(10, quality['duplicate_rows'] / len(df) * 100)
        
        quality['score'] = max(0, score)
        
        # Quality assessment
        if score >= 90:
            quality['assessment'] = 'Excellent'
        elif score >= 75:
            quality['assessment'] = 'Good'
        elif score >= 60:
            quality['assessment'] = 'Fair'
        else:
            quality['assessment'] = 'Poor'
        
        return quality, '').str.replace('%', '')
                        numeric = pd.to_numeric(cleaned, errors='coerce')
                        # If more than 50% converted successfully, use numeric
                        if numeric.notna().sum() > len(df) * 0.5:
                            df[col] = numeric
                    except Exception as e:
                        logger.debug(f"Could not convert column {col} to numeric: {e}")
                        pass
            
            # Ensure we have at least some data
            if len(df) == 0:
                logger.warning("No data rows after preparation")
            
        except Exception as e:
            logger.error(f"Error in _prepare_data: {e}")
            # Return original dataframe if preparation fails
            return df
        
        return df
    
    def _fix_headers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Fix headers intelligently"""
        try:
            # Check if dataframe is empty
            if df.empty:
                logger.warning("Empty dataframe provided")
                return df
            
            # Check if first rows might be headers
            rows_to_check = min(3, len(df))
            
            for i in range(rows_to_check):
                try:
                    row = df.iloc[i]
                    # Count non-numeric values
                    non_numeric = 0
                    for val in row:
                        if pd.notna(val) and not self._is_numeric(str(val)):
                            non_numeric += 1
                    
                    # If mostly non-numeric, use as header
                    if non_numeric > len(row) * 0.6:
                        new_headers = []
                        for j, val in enumerate(row):
                            if pd.notna(val) and str(val).strip():
                                new_headers.append(str(val).strip())
                            else:
                                new_headers.append(f'Column_{j}')
                        
                        df.columns = new_headers
                        # Only drop rows if we have more data
                        if len(df) > i + 1:
                            df = df.iloc[i+1:].reset_index(drop=True)
                        break
                except Exception as e:
                    logger.debug(f"Error checking row {i} for headers: {e}")
                    continue
            
            # Clean column names
            df.columns = [str(col).strip() for col in df.columns]
            
        except Exception as e:
            logger.error(f"Error in _fix_headers: {e}")
        
        return df
    
    def _is_numeric(self, value: str) -> bool:
        """Check if string value is numeric"""
        try:
            float(value.replace(',', '').replace('$', '').replace('%', ''))
            return True
        except:
            return False
    
    def _detect_structure(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect the structure and type of financial statement"""
        structure = {
            'statement_type': 'unknown',
            'time_periods': [],
            'time_orientation': 'unknown',
            'value_columns': [],
            'label_columns': [],
            'key_items': {}
        }
        
        # Detect statement type by scanning all text
        all_text = ' '.join(df.astype(str).values.flatten()).lower()
        
        # Score each type
        cash_flow_score = sum(1 for pattern in ['operating activities', 'investing activities', 
                                               'financing activities', 'cash flow'] if pattern in all_text)
        balance_sheet_score = sum(1 for pattern in ['assets', 'liabilities', 'equity', 
                                                   'balance sheet'] if pattern in all_text)
        income_score = sum(1 for pattern in ['revenue', 'expense', 'profit', 'income statement', 
                                            'profit and loss', 'p&l'] if pattern in all_text)
        
        if cash_flow_score >= max(balance_sheet_score, income_score) and cash_flow_score > 0:
            structure['statement_type'] = 'cash_flow'
        elif balance_sheet_score > income_score and balance_sheet_score > 0:
            structure['statement_type'] = 'balance_sheet'
        elif income_score > 0:
            structure['statement_type'] = 'income_statement'
        
        # Detect time periods
        # Check columns first
        for col in df.columns:
            col_str = str(col)
            for pattern_name, pattern in self.time_patterns.items():
                if re.search(pattern, col_str, re.IGNORECASE):
                    structure['time_periods'].append(col_str)
                    structure['time_orientation'] = 'columns'
                    break
        
        # If no time in columns, check first column values
        if not structure['time_periods'] and len(df.columns) > 0:
            first_col = df.iloc[:, 0].astype(str)
            for val in first_col:
                for pattern_name, pattern in self.time_patterns.items():
                    if re.search(pattern, val, re.IGNORECASE):
                        structure['time_periods'].append(val)
                        structure['time_orientation'] = 'rows'
                        break
        
        # Identify column types
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                structure['value_columns'].append(col)
            else:
                structure['label_columns'].append(col)
        
        # Find key items based on statement type
        structure['key_items'] = self._find_key_items(df, structure)
        
        return structure
    
    def _find_key_items(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Find key financial items in the data"""
        key_items = {}
        
        # Get the first text column as label column
        label_col = None
        for col in df.columns:
            if df[col].dtype == 'object':
                label_col = col
                break
        
        if not label_col:
            logger.warning("No text column found for labels")
            return key_items
        
        # Define search patterns based on statement type
        if structure['statement_type'] == 'cash_flow':
            patterns = {
                'net_profit': ['net profit', 'net income'],
                'operating_cf': ['operating activities', 'cash.*operating'],
                'investing_cf': ['investing activities', 'cash.*investing'],
                'financing_cf': ['financing activities', 'cash.*financing'],
                'cash_change': ['change in cash', 'net.*cash']
            }
        elif structure['statement_type'] == 'balance_sheet':
            patterns = {
                'total_assets': ['total assets'],
                'current_assets': ['current assets'],
                'total_liabilities': ['total liabilities'],
                'current_liabilities': ['current liabilities'],
                'equity': ['equity', 'shareholders equity']
            }
        else:  # income statement
            patterns = {
                'revenue': ['revenue', 'sales', 'total income'],
                'gross_profit': ['gross profit'],
                'operating_profit': ['operating profit', 'operating income'],
                'net_profit': ['net profit', 'net income']
            }
        
        # Search for patterns - use iterrows() instead of manual indexing
        for idx, row in df.iterrows():
            try:
                # Get the label value safely
                label_value = row.get(label_col, '')
                if pd.isna(label_value):
                    continue
                    
                label = str(label_value).lower()
                
                for item_name, item_patterns in patterns.items():
                    for pattern in item_patterns:
                        if pattern in label:
                            key_items[item_name] = {
                                'row_index': idx,
                                'label': str(label_value),
                                'values': {}
                            }
                            # Get values from numeric columns
                            for val_col in structure['value_columns']:
                                if val_col in df.columns:
                                    try:
                                        key_items[item_name]['values'][val_col] = row.get(val_col, 0)
                                    except Exception as e:
                                        logger.debug(f"Could not get value for {val_col}: {e}")
                                        key_items[item_name]['values'][val_col] = 0
                            break
                            
            except Exception as e:
                logger.debug(f"Error processing row {idx}: {e}")
                continue
        
        return key_items
    
    def _perform_analysis(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Perform analysis based on statement type"""
        if structure['statement_type'] == 'cash_flow':
            return self._analyze_cash_flow(df, structure)
        elif structure['statement_type'] == 'balance_sheet':
            return self._analyze_balance_sheet(df, structure)
        elif structure['statement_type'] == 'income_statement':
            return self._analyze_income_statement(df, structure)
        else:
            return self._analyze_general(df, structure)
    
    def _analyze_cash_flow(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze cash flow statement"""
        analysis = {
            'type': 'cash_flow',
            'metrics': {},
            'trends': {}
        }
        
        key_items = structure.get('key_items', {})
        
        # Calculate metrics for each period
        for period in structure['value_columns']:
            period_metrics = {}
            
            # Operating cash flow
            if 'operating_cf' in key_items:
                period_metrics['operating_cash_flow'] = key_items['operating_cf']['values'].get(period, 0)
            
            # Free cash flow
            if 'operating_cf' in key_items and 'investing_cf' in key_items:
                operating = key_items['operating_cf']['values'].get(period, 0)
                investing = key_items['investing_cf']['values'].get(period, 0)
                # Note: investing is usually negative for capex
                period_metrics['free_cash_flow'] = operating + investing
            
            # Net change in cash
            if 'cash_change' in key_items:
                period_metrics['net_cash_change'] = key_items['cash_change']['values'].get(period, 0)
            
            analysis['metrics'][period] = period_metrics
        
        # Calculate trends if multiple periods
        if len(structure['value_columns']) > 1:
            analysis['trends'] = self._calculate_trends(analysis['metrics'])
        
        return analysis
    
    def _analyze_balance_sheet(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze balance sheet"""
        analysis = {
            'type': 'balance_sheet',
            'metrics': {},
            'ratios': {}
        }
        
        key_items = structure.get('key_items', {})
        
        # Calculate ratios for each period
        for period in structure['value_columns']:
            period_ratios = {}
            
            # Current ratio
            if 'current_assets' in key_items and 'current_liabilities' in key_items:
                ca = key_items['current_assets']['values'].get(period, 0)
                cl = key_items['current_liabilities']['values'].get(period, 0)
                if cl > 0:
                    period_ratios['current_ratio'] = ca / cl
            
            # Debt to equity
            if 'total_liabilities' in key_items and 'equity' in key_items:
                debt = key_items['total_liabilities']['values'].get(period, 0)
                equity = key_items['equity']['values'].get(period, 0)
                if equity > 0:
                    period_ratios['debt_to_equity'] = debt / equity
            
            analysis['ratios'][period] = period_ratios
        
        return analysis
    
    def _analyze_income_statement(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze income statement"""
        analysis = {
            'type': 'income_statement',
            'metrics': {},
            'margins': {}
        }
        
        key_items = structure.get('key_items', {})
        
        # Calculate margins for each period
        for period in structure['value_columns']:
            period_margins = {}
            
            # Get revenue for calculations
            revenue = 0
            if 'revenue' in key_items:
                revenue = key_items['revenue']['values'].get(period, 0)
            
            if revenue > 0:
                # Gross margin
                if 'gross_profit' in key_items:
                    gross_profit = key_items['gross_profit']['values'].get(period, 0)
                    period_margins['gross_margin'] = (gross_profit / revenue) * 100
                
                # Operating margin
                if 'operating_profit' in key_items:
                    operating_profit = key_items['operating_profit']['values'].get(period, 0)
                    period_margins['operating_margin'] = (operating_profit / revenue) * 100
                
                # Net margin
                if 'net_profit' in key_items:
                    net_profit = key_items['net_profit']['values'].get(period, 0)
                    period_margins['net_margin'] = (net_profit / revenue) * 100
            
            analysis['margins'][period] = period_margins
            
            # Store raw values too
            analysis['metrics'][period] = {
                'revenue': revenue,
                'gross_profit': key_items.get('gross_profit', {}).get('values', {}).get(period, 0),
                'operating_profit': key_items.get('operating_profit', {}).get('values', {}).get(period, 0),
                'net_profit': key_items.get('net_profit', {}).get('values', {}).get(period, 0)
            }
        
        # Calculate trends
        if len(structure['value_columns']) > 1:
            analysis['trends'] = self._calculate_trends(analysis['metrics'])
        
        return analysis
    
    def _analyze_general(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """General analysis for unidentified statements"""
        analysis = {
            'type': 'general',
            'summary_stats': {},
            'numeric_summary': {}
        }
        
        # Get summary statistics for numeric columns
        numeric_df = df[structure['value_columns']] if structure['value_columns'] else pd.DataFrame()
        if not numeric_df.empty:
            analysis['summary_stats'] = numeric_df.describe().to_dict()
        
        return analysis
    
    def _calculate_trends(self, metrics_dict: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
        """Calculate trends across periods"""
        trends = {}
        periods = list(metrics_dict.keys())
        
        if len(periods) < 2:
            return trends
        
        # Get all metric names
        metric_names = set()
        for period_metrics in metrics_dict.values():
            metric_names.update(period_metrics.keys())
        
        # Calculate trends for each metric
        for metric in metric_names:
            values = []
            for period in periods:
                values.append(metrics_dict[period].get(metric, 0))
            
            # Calculate period-over-period growth
            growth_rates = []
            for i in range(1, len(values)):
                if values[i-1] != 0:
                    growth = ((values[i] - values[i-1]) / abs(values[i-1])) * 100
                    growth_rates.append(growth)
            
            # Determine trend direction
            if growth_rates:
                avg_growth = np.mean(growth_rates)
                if avg_growth > 5:
                    direction = 'increasing'
                elif avg_growth < -5:
                    direction = 'decreasing'
                else:
                    direction = 'stable'
            else:
                direction = 'unknown'
            
            trends[metric] = {
                'values': values,
                'growth_rates': growth_rates,
                'average_growth': np.mean(growth_rates) if growth_rates else 0,
                'direction': direction
            }
        
        return trends
    
    def _generate_insights(self, analysis: Dict[str, Any], structure: Dict[str, Any]) -> List[str]:
        """Generate insights from analysis"""
        insights = []
        
        # Statement type insight
        statement_map = {
            'cash_flow': 'Cash Flow Statement',
            'balance_sheet': 'Balance Sheet',
            'income_statement': 'Income Statement',
            'unknown': 'Financial Statement'
        }
        insights.append(f"📊 Detected {statement_map.get(structure['statement_type'], 'Financial Statement')}")
        
        # Time period insights
        if structure['time_periods']:
            insights.append(f"📅 Found {len(structure['time_periods'])} time periods")
        
        # Analysis-specific insights
        if analysis.get('type') == 'cash_flow':
            # Cash flow insights
            if 'metrics' in analysis and analysis['metrics']:
                latest_period = list(analysis['metrics'].keys())[-1]
                latest_metrics = analysis['metrics'][latest_period]
                
                if 'operating_cash_flow' in latest_metrics:
                    ocf = latest_metrics['operating_cash_flow']
                    if ocf > 0:
                        insights.append(f"✅ Positive operating cash flow in {latest_period}: {ocf:,.0f}")
                    else:
                        insights.append(f"⚠️ Negative operating cash flow in {latest_period}: {ocf:,.0f}")
                
                if 'free_cash_flow' in latest_metrics:
                    fcf = latest_metrics['free_cash_flow']
                    if fcf > 0:
                        insights.append(f"💰 Positive free cash flow: {fcf:,.0f}")
            
            # Trends
            if 'trends' in analysis:
                for metric, trend in analysis['trends'].items():
                    if trend['direction'] != 'unknown':
                        insights.append(
                            f"📈 {metric.replace('_', ' ').title()}: {trend['direction']} "
                            f"({trend['average_growth']:.1f}% avg change)"
                        )
        
        elif analysis.get('type') == 'balance_sheet':
            # Balance sheet insights
            if 'ratios' in analysis and analysis['ratios']:
                latest_period = list(analysis['ratios'].keys())[-1]
                latest_ratios = analysis['ratios'][latest_period]
                
                if 'current_ratio' in latest_ratios:
                    cr = latest_ratios['current_ratio']
                    if cr >= 2:
                        insights.append(f"✅ Strong liquidity - Current Ratio: {cr:.2f}")
                    elif cr >= 1:
                        insights.append(f"📊 Adequate liquidity - Current Ratio: {cr:.2f}")
                    else:
                        insights.append(f"⚠️ Low liquidity - Current Ratio: {cr:.2f}")
                
                if 'debt_to_equity' in latest_ratios:
                    de = latest_ratios['debt_to_equity']
                    if de < 1:
                        insights.append(f"✅ Conservative leverage - D/E Ratio: {de:.2f}")
                    else:
                        insights.append(f"📊 Debt to Equity Ratio: {de:.2f}")
        
        elif analysis.get('type') == 'income_statement':
            # Income statement insights
            if 'margins' in analysis and analysis['margins']:
                latest_period = list(analysis['margins'].keys())[-1]
                latest_margins = analysis['margins'][latest_period]
                
                for margin_type, value in latest_margins.items():
                    insights.append(f"📊 {margin_type.replace('_', ' ').title()}: {value:.1f}%")
            
            # Revenue trends
            if 'trends' in analysis and 'revenue' in analysis['trends']:
                revenue_trend = analysis['trends']['revenue']
                if revenue_trend['direction'] == 'increasing':
                    insights.append(f"📈 Revenue growing at {revenue_trend['average_growth']:.1f}% average")
                elif revenue_trend['direction'] == 'decreasing':
                    insights.append(f"📉 Revenue declining at {revenue_trend['average_growth']:.1f}% average")
        
        return insights
    
    def _generate_recommendations(self, structure: Dict[str, Any], analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        if structure['statement_type'] == 'cash_flow':
            recommendations.extend([
                "1. Monitor operating cash flow trends - ensure it remains positive",
                "2. Analyze free cash flow for investment capacity",
                "3. Review working capital changes for efficiency improvements",
                "4. Compare cash flow to reported profits for quality of earnings",
                "5. Track cash conversion cycle metrics"
            ])
            
            # Specific recommendations based on analysis
            if 'metrics' in analysis and analysis['metrics']:
                latest_metrics = list(analysis['metrics'].values())[-1]
                if latest_metrics.get('operating_cash_flow', 0) < 0:
                    recommendations.insert(0, "⚠️ URGENT: Address negative operating cash flow")
        
        elif structure['statement_type'] == 'balance_sheet':
            recommendations.extend([
                "1. Maintain current ratio above 1.5 for healthy liquidity",
                "2. Monitor debt-to-equity ratio trends",
                "3. Analyze working capital efficiency",
                "4. Review asset utilization metrics",
                "5. Track return on assets (ROA) and return on equity (ROE)"
            ])
            
            # Specific recommendations based on ratios
            if 'ratios' in analysis and analysis['ratios']:
                latest_ratios = list(analysis['ratios'].values())[-1]
                if latest_ratios.get('current_ratio', 1) < 1:
                    recommendations.insert(0, "⚠️ URGENT: Improve liquidity position")
        
        elif structure['statement_type'] == 'income_statement':
            recommendations.extend([
                "1. Focus on gross margin improvement opportunities",
                "2. Analyze operating expenses for cost reduction",
                "3. Compare margins to industry benchmarks",
                "4. Track customer acquisition costs vs lifetime value",
                "5. Monitor revenue mix and concentration"
            ])
            
            # Specific recommendations based on margins
            if 'margins' in analysis and analysis['margins']:
                latest_margins = list(analysis['margins'].values())[-1]
                if latest_margins.get('net_margin', 0) < 5:
                    recommendations.insert(0, "⚠️ Focus on profitability improvement")
        
        else:
            recommendations.extend([
                "1. Identify the type of financial statement for specific analysis",
                "2. Ensure time periods are clearly labeled",
                "3. Verify all numeric values are properly formatted",
                "4. Consider adding more context or labels to the data",
                "5. Review data quality and completeness"
            ])
        
        # Data quality recommendations
        if len(structure['time_periods']) < 3:
            recommendations.append("📊 Include more time periods for better trend analysis")
        
        return recommendations
    
    def _assess_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Assess data quality"""
        total_cells = len(df) * len(df.columns)
        non_null_cells = df.notna().sum().sum()
        
        quality = {
            'completeness': (non_null_cells / total_cells * 100) if total_cells > 0 else 0,
            'missing_values_by_column': df.isnull().sum().to_dict(),
            'duplicate_rows': int(df.duplicated().sum()),
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'numeric_columns': len(df.select_dtypes(include=['number']).columns),
            'text_columns': len(df.select_dtypes(include=['object']).columns)
        }
        
        # Calculate quality score
        score = quality['completeness']
        if quality['duplicate_rows'] > 0:
            score -= min(10, quality['duplicate_rows'] / len(df) * 100)
        
        quality['score'] = max(0, score)
        
        # Quality assessment
        if score >= 90:
            quality['assessment'] = 'Excellent'
        elif score >= 75:
            quality['assessment'] = 'Good'
        elif score >= 60:
            quality['assessment'] = 'Fair'
        else:
            quality['assessment'] = 'Poor'
        
        return quality