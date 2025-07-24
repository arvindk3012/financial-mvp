import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import re
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class UniversalFinancialAnalyzer:
    """
    Universal analyzer that can handle any financial statement format
    Automatically detects structure and provides appropriate analysis
    """
    
    def __init__(self):
        # Comprehensive financial term patterns for detection
        self.financial_patterns = {
            # Income Statement / P&L patterns
            'revenue': {
                'keywords': ['revenue', 'sales', 'income', 'turnover', 'receipts', 'earnings'],
                'exclude': ['expense', 'cost', 'tax'],
                'category': 'income_statement'
            },
            'expense': {
                'keywords': ['expense', 'cost', 'expenditure', 'charges', 'fees', 'depreciation', 'amortization'],
                'exclude': ['income', 'revenue', 'gain'],
                'category': 'income_statement'
            },
            'profit': {
                'keywords': ['profit', 'earnings', 'ebitda', 'ebit', 'margin', 'gain', 'loss'],
                'exclude': [],
                'category': 'income_statement'
            },
            
            # Balance Sheet patterns
            'assets': {
                'keywords': ['asset', 'receivable', 'inventory', 'cash', 'investment', 'property', 'equipment'],
                'exclude': ['liability', 'equity'],
                'category': 'balance_sheet'
            },
            'liabilities': {
                'keywords': ['liability', 'payable', 'debt', 'loan', 'borrowing', 'obligation'],
                'exclude': ['asset', 'equity'],
                'category': 'balance_sheet'
            },
            'equity': {
                'keywords': ['equity', 'capital', 'retained earnings', 'reserves', 'shareholder'],
                'exclude': ['debt', 'liability'],
                'category': 'balance_sheet'
            },
            
            # Cash Flow patterns
            'operating_cf': {
                'keywords': ['operating activities', 'cash flow from operating', 'net profit', 'change in receivables', 
                           'change in inventories', 'change in payables'],
                'exclude': ['investing', 'financing'],
                'category': 'cash_flow'
            },
            'investing_cf': {
                'keywords': ['investing activities', 'cash flow from investing', 'purchase of property', 
                           'acquisition', 'capital expenditure', 'proceeds from disposal'],
                'exclude': ['operating', 'financing'],
                'category': 'cash_flow'
            },
            'financing_cf': {
                'keywords': ['financing activities', 'cash flow from financing', 'dividend', 'loan', 
                           'repayment', 'proceeds from issue', 'treasury'],
                'exclude': ['operating', 'investing'],
                'category': 'cash_flow'
            }
        }
        
        # Time period patterns
        self.time_patterns = {
            'year': r'\b(19|20)\d{2}\b',
            'quarter': r'\b[Qq][1-4]\b|\b[1-4][Qq]\b',
            'month': r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b',
            'date': r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}'
        }
    
    def analyze_financial_data(self, file_path_or_df, **kwargs) -> Dict[str, Any]:
        """
        Main entry point for financial analysis
        Can accept file path or DataFrame
        """
        try:
            # Load data
            if isinstance(file_path_or_df, pd.DataFrame):
                df = file_path_or_df
            else:
                df = self._load_financial_data(file_path_or_df)
            
            # Clean and prepare data
            df = self._prepare_data(df)
            
            # Detect structure
            structure = self._detect_structure(df)
            
            # Perform analysis based on detected type
            analysis_results = {
                'success': True,
                'data_shape': df.shape,
                'structure': structure,
                'statement_type': structure['statement_type'],
                'time_periods': structure['time_periods'],
                'data_preview': df.head(10)
            }
            
            # Run specific analysis
            if structure['statement_type'] == 'cash_flow':
                analysis_results.update(self._analyze_cash_flow(df, structure))
            elif structure['statement_type'] == 'balance_sheet':
                analysis_results.update(self._analyze_balance_sheet(df, structure))
            elif structure['statement_type'] == 'income_statement':
                analysis_results.update(self._analyze_income_statement(df, structure))
            else:
                analysis_results.update(self._analyze_general(df, structure))
            
            # Add insights and recommendations
            analysis_results['insights'] = self._generate_insights(analysis_results)
            analysis_results['recommendations'] = self._generate_recommendations(analysis_results)
            
            return analysis_results
            
        except Exception as e:
            logger.error(f"Analysis error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _load_financial_data(self, file_path) -> pd.DataFrame:
        """Load data from various file formats"""
        if file_path.endswith('.csv'):
            return pd.read_csv(file_path)
        elif file_path.endswith(('.xlsx', '.xls')):
            return pd.read_excel(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_path}")
    
    def _prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and prepare data for analysis"""
        # Remove completely empty rows and columns
        df = df.dropna(how='all').dropna(how='all', axis=1)
        
        # Try to identify and set proper headers
        df = self._fix_headers(df)
        
        # Convert numeric strings to numbers
        df = self._convert_numeric_columns(df)
        
        return df
    
    def _fix_headers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Fix headers intelligently"""
        # Check if first few rows might be headers
        for i in range(min(3, len(df))):
            row = df.iloc[i]
            # If row has mostly non-numeric values, might be header
            non_numeric = sum(not self._is_numeric(val) for val in row if pd.notna(val))
            if non_numeric > len(row) * 0.7:
                # Use this row as header
                new_headers = [str(val) if pd.notna(val) else f'Column_{j}' 
                              for j, val in enumerate(row)]
                df.columns = new_headers
                df = df.iloc[i+1:].reset_index(drop=True)
                break
        
        # Clean column names
        df.columns = [str(col).strip() for col in df.columns]
        
        return df
    
    def _is_numeric(self, value) -> bool:
        """Check if value is numeric"""
        if pd.isna(value):
            return False
        try:
            float(str(value).replace(',', '').replace('$', '').replace('%', ''))
            return True
        except:
            return False
    
    def _convert_numeric_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Convert string numeric columns to actual numbers"""
        for col in df.columns:
            if df[col].dtype == 'object':
                # Try to convert to numeric
                numeric_series = pd.to_numeric(
                    df[col].astype(str).str.replace(',', '').str.replace('$', '').str.replace('%', ''),
                    errors='coerce'
                )
                # If more than 50% converted successfully, use numeric
                if numeric_series.notna().sum() > len(df) * 0.5:
                    df[col] = numeric_series
        
        return df
    
    def _detect_structure(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect the structure and type of financial statement"""
        structure = {
            'statement_type': 'unknown',
            'time_periods': [],
            'time_orientation': 'unknown',  # columns or rows
            'value_columns': [],
            'label_columns': [],
            'detected_sections': {}
        }
        
        # Detect statement type
        all_text = ' '.join(df.astype(str).values.flatten()).lower()
        
        # Score each statement type
        type_scores = {
            'cash_flow': 0,
            'balance_sheet': 0,
            'income_statement': 0
        }
        
        for pattern_name, pattern_info in self.financial_patterns.items():
            for keyword in pattern_info['keywords']:
                if keyword in all_text:
                    type_scores[pattern_info['category']] += 1
        
        # Set statement type
        if type_scores['cash_flow'] > max(type_scores['balance_sheet'], type_scores['income_statement']):
            structure['statement_type'] = 'cash_flow'
        elif type_scores['balance_sheet'] > type_scores['income_statement']:
            structure['statement_type'] = 'balance_sheet'
        elif type_scores['income_statement'] > 0:
            structure['statement_type'] = 'income_statement'
        
        # Detect time periods
        structure['time_periods'] = self._detect_time_periods(df)
        
        # Detect orientation
        if self._check_time_in_columns(df):
            structure['time_orientation'] = 'columns'
        elif self._check_time_in_rows(df):
            structure['time_orientation'] = 'rows'
        
        # Identify value and label columns
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                structure['value_columns'].append(col)
            elif df[col].dtype == 'object':
                structure['label_columns'].append(col)
        
        # Detect sections based on statement type
        structure['detected_sections'] = self._detect_sections(df, structure['statement_type'])
        
        return structure
    
    def _detect_time_periods(self, df: pd.DataFrame) -> List[str]:
        """Detect time periods in the data"""
        periods = []
        
        # Check column names
        for col in df.columns:
            for pattern_name, pattern in self.time_patterns.items():
                if re.search(pattern, str(col), re.IGNORECASE):
                    periods.append(str(col))
                    break
        
        # Check first column values (might be period labels)
        if len(df.columns) > 0 and not periods:
            first_col = df.iloc[:, 0].astype(str)
            for val in first_col.unique():
                for pattern_name, pattern in self.time_patterns.items():
                    if re.search(pattern, val, re.IGNORECASE):
                        periods.append(val)
                        break
        
        return list(set(periods))
    
    def _check_time_in_columns(self, df: pd.DataFrame) -> bool:
        """Check if time periods are in column headers"""
        time_col_count = 0
        for col in df.columns:
            for pattern in self.time_patterns.values():
                if re.search(pattern, str(col), re.IGNORECASE):
                    time_col_count += 1
                    break
        
        return time_col_count >= 2  # At least 2 time periods
    
    def _check_time_in_rows(self, df: pd.DataFrame) -> bool:
        """Check if time periods are in rows"""
        if len(df.columns) == 0:
            return False
        
        first_col = df.iloc[:, 0].astype(str)
        time_row_count = sum(
            any(re.search(pattern, val, re.IGNORECASE) for pattern in self.time_patterns.values())
            for val in first_col
        )
        
        return time_row_count >= 2
    
    def _detect_sections(self, df: pd.DataFrame, statement_type: str) -> Dict[str, List[int]]:
        """Detect major sections in the financial statement"""
        sections = {}
        
        # Get the label column (usually first non-numeric column)
        label_col = None
        for col in df.columns:
            if df[col].dtype == 'object':
                label_col = col
                break
        
        if not label_col:
            return sections
        
        # Search for section headers based on statement type
        if statement_type == 'cash_flow':
            section_keywords = {
                'operating': ['operating activities', 'cash flow from operating'],
                'investing': ['investing activities', 'cash flow from investing'],
                'financing': ['financing activities', 'cash flow from financing']
            }
        elif statement_type == 'balance_sheet':
            section_keywords = {
                'assets': ['assets', 'current assets', 'non-current assets'],
                'liabilities': ['liabilities', 'current liabilities', 'non-current liabilities'],
                'equity': ['equity', 'shareholders equity', 'stockholders equity']
            }
        else:
            section_keywords = {
                'revenue': ['revenue', 'sales', 'income'],
                'expenses': ['expenses', 'costs', 'operating expenses'],
                'profit': ['profit', 'net income', 'earnings']
            }
        
        # Find section rows
        for idx, row in df.iterrows():
            label = str(df.loc[idx, label_col]).lower()
            for section_name, keywords in section_keywords.items():
                if any(keyword in label for keyword in keywords):
                    if section_name not in sections:
                        sections[section_name] = []
                    sections[section_name].append(idx)
        
        return sections
    
    def _analyze_cash_flow(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze cash flow statement"""
        analysis = {
            'cash_flow_analysis': {
                'summary': {},
                'operating_activities': {},
                'investing_activities': {},
                'financing_activities': {},
                'key_metrics': {}
            }
        }
        
        # Extract key figures
        value_cols = structure['value_columns']
        if not value_cols:
            return analysis
        
        # Find key cash flow items
        cf_items = self._extract_cash_flow_items(df, structure)
        
        # Calculate key metrics
        for period_col in value_cols:
            period_metrics = {}
            
            # Operating cash flow
            if 'operating_total' in cf_items:
                period_metrics['operating_cash_flow'] = cf_items['operating_total'].get(period_col, 0)
            
            # Investing cash flow
            if 'investing_total' in cf_items:
                period_metrics['investing_cash_flow'] = cf_items['investing_total'].get(period_col, 0)
            
            # Financing cash flow
            if 'financing_total' in cf_items:
                period_metrics['financing_cash_flow'] = cf_items['financing_total'].get(period_col, 0)
            
            # Free cash flow (Operating - Capital Expenditures)
            if 'operating_total' in cf_items and 'capex' in cf_items:
                period_metrics['free_cash_flow'] = (
                    cf_items['operating_total'].get(period_col, 0) - 
                    abs(cf_items['capex'].get(period_col, 0))
                )
            
            # Net change in cash
            if 'net_change' in cf_items:
                period_metrics['net_change_in_cash'] = cf_items['net_change'].get(period_col, 0)
            
            analysis['cash_flow_analysis']['key_metrics'][period_col] = period_metrics
        
        # Add period-over-period analysis
        if len(value_cols) > 1:
            analysis['cash_flow_analysis']['trends'] = self._calculate_trends(
                analysis['cash_flow_analysis']['key_metrics']
            )
        
        return analysis
    
    def _extract_cash_flow_items(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract specific cash flow items"""
        items = {}
        
        # Get label column
        label_col = structure['label_columns'][0] if structure['label_columns'] else df.columns[0]
        
        # Define patterns for key items
        patterns = {
            'operating_total': ['cash flow from operating', 'operating activities', 'net cash.*operating'],
            'investing_total': ['cash flow from investing', 'investing activities', 'net cash.*investing'],
            'financing_total': ['cash flow from financing', 'financing activities', 'net cash.*financing'],
            'net_profit': ['net profit', 'net income', 'net earnings'],
            'depreciation': ['depreciation', 'amortization'],
            'capex': ['capital expenditure', 'purchase of property', 'property.*equipment'],
            'dividends': ['dividend', 'dividends paid'],
            'net_change': ['change in cash', 'net increase.*cash', 'net decrease.*cash']
        }
        
        # Search for items
        for idx, row in df.iterrows():
            label = str(df.loc[idx, label_col]).lower()
            
            for item_name, item_patterns in patterns.items():
                if any(re.search(pattern, label, re.IGNORECASE) for pattern in item_patterns):
                    items[item_name] = {}
                    for val_col in structure['value_columns']:
                        items[item_name][val_col] = df.loc[idx, val_col]
                    break
        
        return items
    
    def _analyze_balance_sheet(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze balance sheet"""
        analysis = {
            'balance_sheet_analysis': {
                'summary': {},
                'assets': {},
                'liabilities': {},
                'equity': {},
                'ratios': {}
            }
        }
        
        # Extract balance sheet items
        bs_items = self._extract_balance_sheet_items(df, structure)
        
        # Calculate ratios for each period
        for period_col in structure['value_columns']:
            period_ratios = {}
            
            # Current ratio
            if 'current_assets' in bs_items and 'current_liabilities' in bs_items:
                ca = bs_items['current_assets'].get(period_col, 0)
                cl = bs_items['current_liabilities'].get(period_col, 0)
                if cl > 0:
                    period_ratios['current_ratio'] = ca / cl
            
            # Debt to equity ratio
            if 'total_debt' in bs_items and 'total_equity' in bs_items:
                debt = bs_items['total_debt'].get(period_col, 0)
                equity = bs_items['total_equity'].get(period_col, 0)
                if equity > 0:
                    period_ratios['debt_to_equity'] = debt / equity
            
            # Working capital
            if 'current_assets' in bs_items and 'current_liabilities' in bs_items:
                period_ratios['working_capital'] = (
                    bs_items['current_assets'].get(period_col, 0) - 
                    bs_items['current_liabilities'].get(period_col, 0)
                )
            
            analysis['balance_sheet_analysis']['ratios'][period_col] = period_ratios
        
        return analysis
    
    def _extract_balance_sheet_items(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract specific balance sheet items"""
        items = {}
        
        # Similar pattern matching as cash flow
        # Implementation would follow same pattern
        
        return items
    
    def _analyze_income_statement(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze income statement / P&L"""
        analysis = {
            'income_statement_analysis': {
                'summary': {},
                'revenue_analysis': {},
                'expense_analysis': {},
                'profitability_metrics': {}
            }
        }
        
        # Extract P&L items
        pl_items = self._extract_pl_items(df, structure)
        
        # Calculate metrics for each period
        for period_col in structure['value_columns']:
            period_metrics = {}
            
            # Gross margin
            if 'revenue' in pl_items and 'cogs' in pl_items:
                revenue = pl_items['revenue'].get(period_col, 0)
                cogs = pl_items['cogs'].get(period_col, 0)
                if revenue > 0:
                    period_metrics['gross_margin'] = ((revenue - cogs) / revenue) * 100
            
            # Operating margin
            if 'operating_income' in pl_items and 'revenue' in pl_items:
                op_income = pl_items['operating_income'].get(period_col, 0)
                revenue = pl_items['revenue'].get(period_col, 0)
                if revenue > 0:
                    period_metrics['operating_margin'] = (op_income / revenue) * 100
            
            # Net margin
            if 'net_income' in pl_items and 'revenue' in pl_items:
                net_income = pl_items['net_income'].get(period_col, 0)
                revenue = pl_items['revenue'].get(period_col, 0)
                if revenue > 0:
                    period_metrics['net_margin'] = (net_income / revenue) * 100
            
            analysis['income_statement_analysis']['profitability_metrics'][period_col] = period_metrics
        
        return analysis
    
    def _extract_pl_items(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract specific P&L items"""
        items = {}
        
        # Similar pattern matching implementation
        
        return items
    
    def _analyze_general(self, df: pd.DataFrame, structure: Dict[str, Any]) -> Dict[str, Any]:
        """General analysis for unidentified statements"""
        return {
            'general_analysis': {
                'summary_statistics': df.describe().to_dict() if not df.empty else {},
                'data_overview': {
                    'total_rows': len(df),
                    'total_columns': len(df.columns),
                    'numeric_columns': len(structure['value_columns']),
                    'time_periods_found': len(structure['time_periods'])
                }
            }
        }
    
    def _calculate_trends(self, metrics_by_period: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
        """Calculate trends across periods"""
        trends = {}
        
        # Get sorted periods (assuming they're sortable)
        periods = sorted(metrics_by_period.keys())
        
        if len(periods) < 2:
            return trends
        
        # Calculate period-over-period changes
        for metric in metrics_by_period[periods[0]].keys():
            metric_values = [metrics_by_period[p].get(metric, 0) for p in periods]
            
            # Calculate growth rates
            growth_rates = []
            for i in range(1, len(metric_values)):
                if metric_values[i-1] != 0:
                    growth = ((metric_values[i] - metric_values[i-1]) / abs(metric_values[i-1])) * 100
                    growth_rates.append(growth)
            
            trends[metric] = {
                'values': metric_values,
                'periods': periods,
                'growth_rates': growth_rates,
                'average_growth': np.mean(growth_rates) if growth_rates else 0,
                'trend_direction': 'increasing' if np.mean(growth_rates) > 0 else 'decreasing' if np.mean(growth_rates) < 0 else 'stable'
            }
        
        return trends
    
    def _generate_insights(self, analysis_results: Dict[str, Any]) -> List[str]:
        """Generate insights from analysis results"""
        insights = []
        
        # Statement type insight
        statement_type = analysis_results.get('statement_type', 'unknown')
        insights.append(f"📊 Detected {statement_type.replace('_', ' ').title()} statement")
        
        # Time period insights
        periods = analysis_results.get('time_periods', [])
        if periods:
            insights.append(f"📅 Found {len(periods)} time periods: {', '.join(periods[:3])}")
        
        # Statement-specific insights
        if 'cash_flow_analysis' in analysis_results:
            cf = analysis_results['cash_flow_analysis']
            if 'trends' in cf:
                for metric, trend_data in cf['trends'].items():
                    if 'trend_direction' in trend_data:
                        insights.append(
                            f"💰 {metric.replace('_', ' ').title()}: {trend_data['trend_direction']} trend "
                            f"({trend_data['average_growth']:.1f}% avg change)"
                        )
        
        elif 'balance_sheet_analysis' in analysis_results:
            bs = analysis_results['balance_sheet_analysis']
            if 'ratios' in bs:
                # Get latest period ratios
                latest_period = list(bs['ratios'].keys())[-1] if bs['ratios'] else None
                if latest_period and latest_period in bs['ratios']:
                    latest_ratios = bs['ratios'][latest_period]
                    if 'current_ratio' in latest_ratios:
                        insights.append(f"📊 Current Ratio: {latest_ratios['current_ratio']:.2f}")
                    if 'debt_to_equity' in latest_ratios:
                        insights.append(f"💳 Debt to Equity: {latest_ratios['debt_to_equity']:.2f}")
        
        return insights
    
    def _generate_recommendations(self, analysis_results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        statement_type = analysis_results.get('statement_type', 'unknown')
        
        if statement_type == 'cash_flow':
            recommendations.extend([
                "1. Review Operating Cash Flow trends - positive and growing is ideal",
                "2. Analyze Free Cash Flow (Operating CF - CapEx) for investment capacity",
                "3. Check cash conversion cycle efficiency",
                "4. Monitor financing activities for debt management",
                "5. Compare cash flow to net income for earnings quality"
            ])
        
        elif statement_type == 'balance_sheet':
            recommendations.extend([
                "1. Monitor liquidity ratios (Current Ratio should be > 1.5)",
                "2. Track debt levels and debt-to-equity trends",
                "3. Analyze asset utilization and efficiency",
                "4. Review working capital management",
                "5. Check for any off-balance sheet items"
            ])
        