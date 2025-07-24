import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional

class ChartGenerator:
    """Generate various charts for financial data visualization"""
    
    @staticmethod
    def create_time_series_chart(
        df: pd.DataFrame, 
        date_col: str, 
        value_cols: List[str],
        title: str = "Time Series Analysis"
    ) -> go.Figure:
        """Create time series line chart"""
        fig = go.Figure()
        
        for col in value_cols:
            fig.add_trace(go.Scatter(
                x=df[date_col],
                y=df[col],
                mode='lines+markers',
                name=col,
                line=dict(width=2),
                marker=dict(size=6)
            ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Date",
            yaxis_title="Value",
            hovermode='x unified',
            template='plotly_white',
            height=500
        )
        
        return fig
    
    @staticmethod
    def create_distribution_chart(
        df: pd.DataFrame,
        column: str,
        bins: int = 30
    ) -> go.Figure:
        """Create histogram with distribution overlay"""
        fig = go.Figure()
        
        fig.add_trace(go.Histogram(
            x=df[column],
            nbinsx=bins,
            name='Distribution',
            marker_color='lightblue',
            opacity=0.7
        ))
        
        # Add mean line
        mean_val = df[column].mean()
        fig.add_vline(
            x=mean_val,
            line_dash="dash",
            line_color="red",
            annotation_text=f"Mean: {mean_val:.2f}"
        )
        
        fig.update_layout(
            title=f"Distribution of {column}",
            xaxis_title=column,
            yaxis_title="Frequency",
            template='plotly_white',
            showlegend=False,
            height=400
        )
        
        return fig
    
    @staticmethod
    def create_correlation_heatmap(
        df: pd.DataFrame,
        columns: Optional[List[str]] = None
    ) -> go.Figure:
        """Create correlation heatmap"""
        if columns:
            corr_matrix = df[columns].corr()
        else:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            corr_matrix = df[numeric_cols].corr()
        
        fig = go.Figure(data=go.Heatmap(
            z=corr_matrix.values,
            x=corr_matrix.columns,
            y=corr_matrix.columns,
            colorscale='RdBu',
            zmid=0,
            text=corr_matrix.values.round(2),
            texttemplate='%{text}',
            textfont={"size": 10},
            hoverongaps=False
        ))
        
        fig.update_layout(
            title="Correlation Matrix",
            template='plotly_white',
            height=600,
            width=800
        )
        
        return fig
    
    @staticmethod
    def create_pie_chart(
        df: pd.DataFrame,
        labels_col: str,
        values_col: str,
        title: str = "Distribution"
    ) -> go.Figure:
        """Create pie chart"""
        # Get top 10 categories
        top_categories = df.nlargest(10, values_col)
        
        fig = go.Figure(data=[go.Pie(
            labels=top_categories[labels_col],
            values=top_categories[values_col],
            hole=0.3
        )])
        
        fig.update_layout(
            title=title,
            template='plotly_white',
            height=500
        )
        
        return fig
    
    @staticmethod
    def create_box_plot(
        df: pd.DataFrame,
        columns: List[str],
        title: str = "Box Plot Analysis"
    ) -> go.Figure:
        """Create box plot for multiple columns"""
        fig = go.Figure()
        
        for col in columns:
            fig.add_trace(go.Box(
                y=df[col],
                name=col,
                boxpoints='outliers'
            ))
        
        fig.update_layout(
            title=title,
            yaxis_title="Value",
            template='plotly_white',
            height=500
        )
        
        return fig
    
    @staticmethod
    def create_trend_chart(
        df: pd.DataFrame,
        date_col: str,
        value_col: str,
        title: str = "Trend Analysis"
    ) -> go.Figure:
        """Create trend chart with moving average"""
        fig = go.Figure()
        
        # Original data
        fig.add_trace(go.Scatter(
            x=df[date_col],
            y=df[value_col],
            mode='lines',
            name='Actual',
            line=dict(color='lightgray', width=1)
        ))
        
        # 7-day moving average
        if len(df) >= 7:
            ma7 = df[value_col].rolling(window=7).mean()
            fig.add_trace(go.Scatter(
                x=df[date_col],
                y=ma7,
                mode='lines',
                name='7-day MA',
                line=dict(color='blue', width=2)
            ))
        
        # 30-day moving average
        if len(df) >= 30:
            ma30 = df[value_col].rolling(window=30).mean()
            fig.add_trace(go.Scatter(
                x=df[date_col],
                y=ma30,
                mode='lines',
                name='30-day MA',
                line=dict(color='red', width=2)
            ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Date",
            yaxis_title=value_col,
            hovermode='x unified',
            template='plotly_white',
            height=500
        )
        
        return fig
    
    @staticmethod
    def create_summary_dashboard(
        df: pd.DataFrame,
        metrics: Dict[str, Any]
    ) -> List[go.Figure]:
        """Create a set of charts for dashboard"""
        charts = []
        
        # Identify numeric and date columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        date_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
        
        # Time series if date column exists
        if date_cols and numeric_cols:
            charts.append(ChartGenerator.create_time_series_chart(
                df, 
                date_cols[0], 
                numeric_cols[:3],
                "Time Series Overview"
            ))
        
        # Distribution charts for top numeric columns
        for col in numeric_cols[:2]:
            charts.append(ChartGenerator.create_distribution_chart(df, col))
        
        # Correlation heatmap if enough numeric columns
        if len(numeric_cols) >= 3:
            charts.append(ChartGenerator.create_correlation_heatmap(df, numeric_cols[:10]))
        
        return charts