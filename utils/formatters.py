from typing import Any, Dict, List
import pandas as pd
import numpy as np
from datetime import datetime

class DataFormatter:
    """Utilities for formatting data for display"""
    
    @staticmethod
    def format_number(value: float, decimals: int = 2, prefix: str = "", suffix: str = "") -> str:
        """Format number with thousands separator"""
        if pd.isna(value):
            return "N/A"
        
        if abs(value) >= 1e9:
            return f"{prefix}{value/1e9:.{decimals}f}B{suffix}"
        elif abs(value) >= 1e6:
            return f"{prefix}{value/1e6:.{decimals}f}M{suffix}"
        elif abs(value) >= 1e3:
            return f"{prefix}{value/1e3:.{decimals}f}K{suffix}"
        else:
            return f"{prefix}{value:,.{decimals}f}{suffix}"
    
    @staticmethod
    def format_percentage(value: float, decimals: int = 1) -> str:
        """Format value as percentage"""
        if pd.isna(value):
            return "N/A"
        return f"{value:.{decimals}f}%"
    
    @staticmethod
    def format_currency(value: float, currency: str = "$") -> str:
        """Format value as currency"""
        return DataFormatter.format_number(value, decimals=2, prefix=currency)
    
    @staticmethod
    def format_date(date_value, format_str: str = "%Y-%m-%d") -> str:
        """Format date value"""
        if pd.isna(date_value):
            return "N/A"
        
        if isinstance(date_value, str):
            try:
                date_value = pd.to_datetime(date_value)
            except:
                return date_value
        
        if isinstance(date_value, (datetime, pd.Timestamp)):
            return date_value.strftime(format_str)
        
        return str(date_value)
    
    @staticmethod
    def format_dataframe_for_display(df: pd.DataFrame, max_rows: int = 100) -> pd.DataFrame:
        """Format dataframe for display in Streamlit"""
        # Limit rows
        display_df = df.head(max_rows).copy()
        
        # Convert all columns to string to avoid Arrow serialization issues
        for col in display_df.columns:
            if pd.api.types.is_numeric_dtype(display_df[col]):
                # Format numeric columns
                if 'price' in str(col).lower() or 'amount' in str(col).lower() or 'value' in str(col).lower():
                    display_df[col] = display_df[col].apply(lambda x: DataFormatter.format_currency(x) if pd.notna(x) else '')
                elif 'percent' in str(col).lower() or 'rate' in str(col).lower():
                    display_df[col] = display_df[col].apply(lambda x: DataFormatter.format_percentage(x) if pd.notna(x) else '')
                else:
                    display_df[col] = display_df[col].apply(lambda x: DataFormatter.format_number(x) if pd.notna(x) else '')
            elif pd.api.types.is_datetime64_any_dtype(display_df[col]):
                # Format date columns
                display_df[col] = display_df[col].apply(lambda x: DataFormatter.format_date(x) if pd.notna(x) else '')
            else:
                # Ensure all other columns are strings
                display_df[col] = display_df[col].fillna('').astype(str)
        
        return display_df
    
    @staticmethod
    def create_summary_metrics(df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Create summary metrics for display"""
        metrics = []
        
        # Total records
        metrics.append({
            "label": "Total Records",
            "value": DataFormatter.format_number(len(df), decimals=0),
            "delta": None
        })
        
        # Numeric columns summary
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols[:5]:  # Limit to first 5 numeric columns
            metrics.append({
                "label": f"Average {col}",
                "value": DataFormatter.format_number(df[col].mean()),
                "delta": f"±{DataFormatter.format_number(df[col].std())}"
            })
        
        return metrics
    
    @staticmethod
    def format_analysis_results(analysis_text: str) -> str:
        """Format AI analysis results for better display"""
        # Add markdown formatting
        lines = analysis_text.split('\n')
        formatted_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                formatted_lines.append("")
                continue
            
            # Convert section headers to markdown headers
            if line.endswith(':') and len(line.split()) < 5:
                formatted_lines.append(f"\n### {line}")
            # Convert bullet points to markdown
            elif line.startswith(('•', '-', '*')):
                formatted_lines.append(f"- {line[1:].strip()}")
            elif line[0:2] in ['1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.']:
                formatted_lines.append(line)
            else:
                formatted_lines.append(line)
        
        return '\n'.join(formatted_lines)