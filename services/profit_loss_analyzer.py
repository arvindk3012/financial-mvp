import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import logging
from datetime import datetime
import plotly.graph_objects as go
import plotly.express as px

logger = logging.getLogger(__name__)

def validate_mapping(df, revenue, costs, confirmed=False):
    if not df.columns.is_unique or not revenue or not costs:
        raise ValueError("Select both sales and cost fields with unique column names.")
    if len(set(revenue + costs)) != len(revenue + costs):
        raise ValueError("Each field may appear only once.")
    if not confirmed and (len(revenue) != 1 or len(costs) != 1):
        raise ValueError("Confirm one sales and one cost field. Exclude subtotal columns.")
    if set(revenue).intersection(costs):
        raise ValueError("Sales and cost fields must differ.")
    for field in revenue + costs:
        values = df[field]
        if (not pd.api.types.is_numeric_dtype(values) or values.isna().any()
                or not np.isfinite(values).all()):
            raise ValueError(f"Review missing or invalid amounts in {field}.")


class ProfitLossAnalyzer:
    """Advanced Profit & Loss analysis with multiple factors"""
    
    def __init__(self):
        self.revenue_keywords = ['revenue', 'income', 'sales', 'turnover', 'receipts']
        self.expense_keywords = ['expense', 'cost', 'expenditure', 'payment', 'outgoing']
        
    def analyze_by_factors(
        self, 
        df: pd.DataFrame, 
        factors: List[str],
        date_column: Optional[str] = None,
        revenue_columns: Optional[List[str]] = None,
        expense_columns: Optional[List[str]] = None,
        confirmed_components: bool = False
    ) -> Dict[str, Any]:
        """
        Analyze P&L by multiple factors (department, region, product, etc.)
        
        Args:
            df: Financial data
            factors: List of columns to group by (e.g., ['department', 'region'])
            date_column: Date column for time-based analysis
            revenue_columns: Specific revenue columns
            expense_columns: Specific expense columns
        """
        try:
            # Auto-detect financial columns if not provided
            if revenue_columns is None or expense_columns is None:
                confirmed_components = False
            if revenue_columns is None:
                revenue_columns = self._detect_financial_columns(df, self.revenue_keywords)
            if expense_columns is None:
                expense_columns = self._detect_financial_columns(df, self.expense_keywords)
            
            validate_mapping(df, revenue_columns, expense_columns, confirmed_components)
            df = df.copy()
            for factor in factors:
                if factor in df and df[factor].isna().any():
                    df[factor] = df[factor].astype(object).fillna("Unassigned")
            logger.info(f"Revenue columns: {revenue_columns}")
            logger.info(f"Expense columns: {expense_columns}")
            
            results = {
                "summary": self._calculate_overall_pl(df, revenue_columns, expense_columns),
                "by_factors": {},
                "trends": {},
                "insights": [],
                "visualizations": []
            }
            
            # Analyze by each factor
            for factor in factors:
                if factor in df.columns:
                    factor_analysis = self._analyze_by_factor(
                        df, factor, revenue_columns, expense_columns
                    )
                    results["by_factors"][factor] = factor_analysis
                    
                    # Create visualization
                    fig = self._create_pl_chart(factor_analysis, factor)
                    results["visualizations"].append({
                        "type": "bar_chart",
                        "title": f"P&L by {factor}",
                        "figure": fig
                    })
            
            # Multi-factor analysis if more than one factor
            if len(factors) > 1:
                multi_factor_analysis = self._analyze_multi_factors(
                    df, factors, revenue_columns, expense_columns
                )
                results["multi_factor"] = multi_factor_analysis
            
            # Time-based analysis if date column provided
            if date_column and date_column in df.columns:
                time_analysis = self._analyze_time_trends(
                    df, date_column, revenue_columns, expense_columns, factors
                )
                results["trends"] = time_analysis
            
            # Generate insights
            results["insights"] = self._generate_insights(results)
            
            return results
            
        except Exception as e:
            logger.error(f"P&L analysis error: {e}")
            raise
    
    def _detect_financial_columns(self, df: pd.DataFrame, keywords: List[str]) -> List[str]:
        """Auto-detect financial columns based on keywords"""
        columns = []
        for col in df.columns:
            col_lower = col.lower()
            if any(keyword in col_lower for keyword in keywords):
                if pd.api.types.is_numeric_dtype(df[col]):
                    columns.append(col)
        return columns
    
    def _calculate_overall_pl(
        self, 
        df: pd.DataFrame, 
        revenue_cols: List[str], 
        expense_cols: List[str]
    ) -> Dict[str, float]:
        """Calculate overall P&L summary"""
        total_revenue = df[revenue_cols].sum().sum() if revenue_cols else 0
        total_expense = df[expense_cols].sum().sum() if expense_cols else 0
        net_profit = total_revenue - total_expense
        margin = (net_profit / total_revenue * 100) if total_revenue > 0 else None
        
        return {
            "total_revenue": float(total_revenue),
            "total_expense": float(total_expense),
            "net_profit": float(net_profit),
            "profit_margin": float(margin) if margin is not None else None,
            "expense_ratio": float(total_expense / total_revenue * 100) if total_revenue > 0 else None
        }
    
    def _analyze_by_factor(
        self, 
        df: pd.DataFrame, 
        factor: str, 
        revenue_cols: List[str], 
        expense_cols: List[str]
    ) -> pd.DataFrame:
        """Analyze P&L by a single factor"""
        grouped_data = []
        
        for value in df[factor].unique():
            if pd.notna(value):
                factor_df = df[df[factor] == value]
                
                revenue = factor_df[revenue_cols].sum().sum() if revenue_cols else 0
                expense = factor_df[expense_cols].sum().sum() if expense_cols else 0
                profit = revenue - expense
                margin = (profit / revenue * 100) if revenue > 0 else None
                
                grouped_data.append({
                    factor: value,
                    'revenue': revenue,
                    'expense': expense,
                    'profit': profit,
                    'margin_%': margin,
                    'record_count': len(factor_df)
                })
        
        return pd.DataFrame(grouped_data).sort_values('profit', ascending=False)
    
    def _analyze_multi_factors(
        self, 
        df: pd.DataFrame, 
        factors: List[str], 
        revenue_cols: List[str], 
        expense_cols: List[str]
    ) -> Dict[str, Any]:
        """Analyze P&L by multiple factors simultaneously"""
        # Group by multiple factors
        grouped = df.groupby(factors)
        
        results = []
        for name, group in grouped:
            revenue = group[revenue_cols].sum().sum() if revenue_cols else 0
            expense = group[expense_cols].sum().sum() if expense_cols else 0
            profit = revenue - expense
            
            result = {col: val for col, val in zip(factors, name)}
            result.update({
                'revenue': revenue,
                'expense': expense,
                'profit': profit,
                'margin_%': (profit / revenue * 100) if revenue > 0 else None,
                'records': len(group)
            })
            results.append(result)
        
        multi_df = pd.DataFrame(results).sort_values('profit', ascending=False)
        
        # Create pivot tables for better insights
        pivot_tables = {}
        if len(factors) == 2:
            pivot_tables['revenue'] = multi_df.pivot(
                index=factors[0], columns=factors[1], values='revenue'
            ).fillna(0)
            pivot_tables['profit'] = multi_df.pivot(
                index=factors[0], columns=factors[1], values='profit'
            ).fillna(0)
        
        return {
            'detailed': multi_df,
            'pivot_tables': pivot_tables,
            'top_combinations': multi_df.head(10),
            'bottom_combinations': multi_df.tail(10)
        }
    
    def _analyze_time_trends(
        self, 
        df: pd.DataFrame, 
        date_col: str, 
        revenue_cols: List[str], 
        expense_cols: List[str],
        factors: List[str]
    ) -> Dict[str, Any]:
        """Analyze P&L trends over time"""
        # Convert to datetime
        df[date_col] = pd.to_datetime(df[date_col])
        if df[date_col].isna().any():
            raise ValueError("Review missing dates before calculating trends.")
        
        # Monthly trends
        df['year_month'] = df[date_col].dt.to_period('M')
        monthly = df.groupby('year_month').agg({
            **{col: 'sum' for col in revenue_cols},
            **{col: 'sum' for col in expense_cols}
        })
        
        monthly['total_revenue'] = monthly[revenue_cols].sum(axis=1) if revenue_cols else 0
        monthly['total_expense'] = monthly[expense_cols].sum(axis=1) if expense_cols else 0
        monthly['profit'] = monthly['total_revenue'] - monthly['total_expense']
        
        # Quarterly trends
        df['quarter'] = df[date_col].dt.to_period('Q')
        quarterly = df.groupby('quarter').agg({
            **{col: 'sum' for col in revenue_cols},
            **{col: 'sum' for col in expense_cols}
        })
        
        quarterly['total_revenue'] = quarterly[revenue_cols].sum(axis=1) if revenue_cols else 0
        quarterly['total_expense'] = quarterly[expense_cols].sum(axis=1) if expense_cols else 0
        quarterly['profit'] = quarterly['total_revenue'] - quarterly['total_expense']
        
        # Trends by factors
        factor_trends = {}
        for factor in factors:
            if factor in df.columns:
                factor_trend = df.groupby([df[date_col].dt.to_period('M'), factor]).agg({
                    **{col: 'sum' for col in revenue_cols if col in df.columns},
                    **{col: 'sum' for col in expense_cols if col in df.columns}
                })
                factor_trends[factor] = factor_trend
        
        return {
            'monthly': monthly,
            'quarterly': quarterly,
            'factor_trends': factor_trends,
            'growth_rates': self._calculate_growth_rates(monthly)
        }
    
    def _calculate_growth_rates(self, time_series_df: pd.DataFrame) -> Dict[str, float]:
        """Calculate various growth rates"""
        if len(time_series_df) < 2:
            return {}
        
        # Compare adjacent calendar months only, excluding nonpositive baselines.
        monthly = time_series_df.reindex(pd.period_range(
            time_series_df.index.min(), time_series_df.index.max(), freq="M"))
        def average(series):
            previous = series.shift()
            rates = (series / previous.where(previous > 0) - 1).dropna()
            return float(rates.mean() * 100) if not rates.empty else None

        sales = monthly['total_revenue']
        span = len(monthly) - 1
        cagr = None
        if span >= 12 and sales.iloc[0] > 0 and sales.iloc[-1] >= 0:
            cagr = float(((sales.iloc[-1] / sales.iloc[0]) ** (12 / span) - 1) * 100)
        return {
            'avg_revenue_growth_%': average(sales),
            'avg_expense_growth_%': average(monthly['total_expense']),
            'avg_profit_growth_%': average(monthly['profit']),
            'revenue_cagr_%': cagr
        }

    def _create_pl_chart(self, analysis_df: pd.DataFrame, factor: str) -> go.Figure:
        """Create P&L visualization"""
        fig = go.Figure()
        
        # Add revenue bars
        fig.add_trace(go.Bar(
            x=analysis_df[factor],
            y=analysis_df['revenue'],
            name='Revenue',
            marker_color='green'
        ))
        
        # Add expense bars
        fig.add_trace(go.Bar(
            x=analysis_df[factor],
            y=analysis_df['expense'],
            name='Expense',
            marker_color='red'
        ))
        
        # Add profit line
        fig.add_trace(go.Scatter(
            x=analysis_df[factor],
            y=analysis_df['profit'],
            name='Profit',
            mode='lines+markers',
            line=dict(color='blue', width=3),
            yaxis='y2'
        ))
        
        fig.update_layout(
            title=f'Profit & Loss Analysis by {factor}',
            xaxis_title=factor,
            yaxis_title='Amount',
            yaxis2=dict(
                title='Profit',
                overlaying='y',
                side='right'
            ),
            hovermode='x unified',
            template='plotly_white'
        )
        
        return fig
    
    def _generate_insights(self, results: Dict[str, Any]) -> List[str]:
        """Generate automated insights from P&L analysis"""
        insights = []
        
        # Overall P&L insights
        summary = results['summary']
        if summary['profit_margin'] is None:
            insights.append("Margin unavailable for non-positive revenue.")
        elif summary['profit_margin'] < 10:
            insights.append(f"⚠️ Low profit margin ({summary['profit_margin']:.1f}%) - consider cost optimization")
        elif summary['profit_margin'] > 30:
            insights.append(f"✅ Excellent profit margin ({summary['profit_margin']:.1f}%)")
        
        # Factor-based insights
        for factor, analysis in results['by_factors'].items():
            if isinstance(analysis, pd.DataFrame) and len(analysis) > 0:
                top_performer = analysis.iloc[0]
                insights.append(f"🏆 Best performing {factor}: {top_performer[factor]} with {top_performer['profit']:.0f} profit")
                
                # Find loss-making segments
                loss_makers = analysis[analysis['profit'] < 0]
                if len(loss_makers) > 0:
                    insights.append(f"⚠️ {len(loss_makers)} {factor}(s) are making losses")
        
        # Trend insights
        if 'trends' in results and results['trends']:
            growth_rates = results['trends'].get('growth_rates', {})
            if (growth_rates.get('avg_revenue_growth_%') or 0) < 0:
                insights.append("📉 Revenue is declining - urgent attention needed")
            elif (growth_rates.get('avg_revenue_growth_%') or 0) > 10:
                insights.append("📈 Strong revenue growth trend")
        
        return insights
    
    def export_pl_report(self, results: Dict[str, Any], format: str = 'excel') -> bytes:
        """Export P&L analysis results"""
        if format == 'excel':
            import io
            buffer = io.BytesIO()
            
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                # Summary sheet
                summary_df = pd.DataFrame([results['summary']])
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                
                # Factor analysis sheets
                for factor, analysis in results['by_factors'].items():
                    if isinstance(analysis, pd.DataFrame):
                        analysis.to_excel(writer, sheet_name=f'By_{factor[:30]}', index=False)
                
                # Multi-factor analysis
                if 'multi_factor' in results:
                    multi_df = results['multi_factor']['detailed']
                    if isinstance(multi_df, pd.DataFrame):
                        multi_df.to_excel(writer, sheet_name='Multi_Factor', index=False)
            
            buffer.seek(0)
            return buffer.getvalue()
        
        return b''
