import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
import logging
from datetime import datetime
import json
import traceback

# Set up more detailed logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class DataProcessor:
    """Service for processing financial data files"""
    
    @staticmethod
    def process_file(file_content, filename: str) -> Dict[str, Any]:
        """
        Process uploaded file and extract relevant information
        
        Args:
            file_content: File content from Streamlit uploader
            filename: Name of the file
            
        Returns:
            Dictionary containing processed data and metadata
        """
        try:
            logger.info(f"Starting to process file: {filename}")
            
            # Read the file based on extension
            if filename.endswith('.csv'):
                df = pd.read_csv(file_content)
            elif filename.endswith(('.xlsx', '.xls')):
                # For .xls files, try with xlrd engine
                try:
                    df = pd.read_excel(file_content, engine='xlrd' if filename.endswith('.xls') else None)
                    logger.info(f"Successfully read Excel file, shape: {df.shape}")
                except Exception as e:
                    logger.warning(f"First attempt failed: {e}, trying without header")
                    # Try without header if first attempt fails
                    try:
                        df = pd.read_excel(file_content, header=None, engine='xlrd' if filename.endswith('.xls') else None)
                        logger.info(f"Read Excel without header, shape: {df.shape}")
                    except Exception as e2:
                        logger.error(f"Second attempt failed: {e2}")
                        raise
            else:
                raise ValueError(f"Unsupported file type: {filename}")
            
            logger.info(f"Initial DataFrame shape: {df.shape}")
            logger.info(f"Initial DataFrame columns: {list(df.columns)[:10]}")  # First 10 columns
            
            # Clean the dataframe
            df = DataProcessor._clean_dataframe(df)
            logger.info(f"Cleaned DataFrame shape: {df.shape}")
            
            # Process and analyze the data
            processed_data = {
                "filename": filename,
                "dataframe": df,
                "metadata": DataProcessor._extract_metadata(df),
                "summary": DataProcessor._generate_summary(df),
                "quality_report": DataProcessor._assess_data_quality(df),
                "processed_at": datetime.utcnow().isoformat()
            }
            
            logger.info("File processing completed successfully")
            return processed_data
            
        except Exception as e:
            logger.error(f"Error processing file {filename}: {str(e)}")
            logger.error(f"Full traceback: {traceback.format_exc()}")
            raise
    
    @staticmethod
    def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """Clean dataframe to fix common issues"""
        try:
            logger.debug("Starting dataframe cleaning")
            
            # Create a copy to avoid modifying original
            df_clean = df.copy()
            
            # Remove completely empty rows and columns
            logger.debug(f"Before removing empty rows/cols: {df_clean.shape}")
            df_clean = df_clean.dropna(how='all', axis=0)
            df_clean = df_clean.dropna(how='all', axis=1)
            logger.debug(f"After removing empty rows/cols: {df_clean.shape}")
            
            # Check if dataframe is empty
            if df_clean.empty:
                logger.warning("DataFrame is empty after cleaning")
                return df_clean
            
            # Clean column names
            df_clean.columns = [str(col).strip() for col in df_clean.columns]
            
            # Replace 'Unnamed' columns with more descriptive names
            unnamed_count = 0
            new_columns = []
            for col in df_clean.columns:
                if 'Unnamed' in str(col):
                    new_columns.append(f'Column_{unnamed_count}')
                    unnamed_count += 1
                else:
                    new_columns.append(col)
            df_clean.columns = new_columns
            
            logger.debug(f"Column names after cleaning: {list(df_clean.columns)}")
            
            # Try to infer better data types for each column
            for col in df_clean.columns:
                try:
                    # Get the column's current dtype
                    current_dtype = str(df_clean[col].dtype)
                    logger.debug(f"Processing column '{col}' with dtype: {current_dtype}")
                    
                    # Skip if column is empty
                    if df_clean[col].dropna().empty:
                        continue
                    
                    # Only process object type columns
                    if current_dtype == 'object':
                        # Try to convert to numeric
                        numeric_series = pd.to_numeric(df_clean[col], errors='coerce')
                        # If more than 50% of values converted successfully, use numeric
                        if numeric_series.notna().sum() > len(df_clean[col]) * 0.5:
                            df_clean[col] = numeric_series
                            logger.debug(f"Converted column '{col}' to numeric")
                except Exception as e:
                    logger.debug(f"Could not process column '{col}': {e}")
                    continue
            
            logger.debug("Dataframe cleaning completed")
            return df_clean
            
        except Exception as e:
            logger.error(f"Error in _clean_dataframe: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            # Return original dataframe if cleaning fails
            return df
    
    @staticmethod
    def _extract_metadata(df: pd.DataFrame) -> Dict[str, Any]:
        """Extract metadata from dataframe"""
        try:
            metadata = {
                "total_records": len(df),
                "total_columns": len(df.columns),
                "columns": df.columns.tolist(),
                "data_types": {},
                "memory_usage": df.memory_usage(deep=True).sum() / 1024 / 1024,  # MB
                "shape": df.shape
            }
            
            # Get data types for each column
            for col in df.columns:
                metadata["data_types"][col] = str(df[col].dtype)
            
            return metadata
        except Exception as e:
            logger.error(f"Error in _extract_metadata: {e}")
            return {
                "total_records": len(df),
                "total_columns": len(df.columns),
                "columns": df.columns.tolist(),
                "data_types": {},
                "memory_usage": 0,
                "shape": df.shape
            }
    
    @staticmethod
    def _generate_summary(df: pd.DataFrame) -> Dict[str, Any]:
        """Generate comprehensive summary of the data"""
        summary = {
            "columns": df.columns.tolist(),
            "total_records": len(df),
            "statistics": {},
            "date_columns": [],
            "numeric_columns": [],
            "categorical_columns": [],
            "missing_values": {}
        }
        
        try:
            # Identify column types and collect info
            for col in df.columns:
                try:
                    # Get column dtype safely
                    col_series = df[col]
                    col_dtype_str = str(col_series.dtype)
                    
                    logger.debug(f"Analyzing column '{col}' with dtype: {col_dtype_str}")
                    
                    # Count missing values
                    missing_count = col_series.isnull().sum()
                    if missing_count > 0:
                        summary["missing_values"][col] = {
                            "count": int(missing_count),
                            "percentage": float((missing_count / len(df) * 100).round(2))
                        }
                    
                    # Categorize columns based on dtype string
                    if 'datetime' in col_dtype_str:
                        summary["date_columns"].append(col)
                    elif col_dtype_str in ['int64', 'float64', 'int32', 'float32', 'int16', 'float16']:
                        summary["numeric_columns"].append(col)
                    else:
                        summary["categorical_columns"].append(col)
                        
                except Exception as e:
                    logger.debug(f"Error processing column '{col}': {e}")
                    summary["categorical_columns"].append(col)  # Default to categorical
            
            # Generate statistics for numeric columns
            if summary["numeric_columns"]:
                try:
                    numeric_df = df[summary["numeric_columns"]]
                    numeric_stats = numeric_df.describe().round(2).to_dict()
                    
                    # Clean up any NaN or inf values
                    for col in numeric_stats:
                        for stat in numeric_stats[col]:
                            value = numeric_stats[col][stat]
                            if pd.isna(value) or (isinstance(value, float) and np.isinf(value)):
                                numeric_stats[col][stat] = None
                    
                    summary["statistics"] = numeric_stats
                except Exception as e:
                    logger.warning(f"Could not generate statistics: {e}")
                    summary["statistics"] = {}
            
            logger.debug(f"Summary generation completed. Found {len(summary['numeric_columns'])} numeric columns")
            
        except Exception as e:
            logger.error(f"Error in _generate_summary: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
        
        return summary
    
    @staticmethod
    def _assess_data_quality(df: pd.DataFrame) -> Dict[str, Any]:
        """Assess data quality and identify issues"""
        quality_report = {
            "overall_score": 100.0,
            "issues": [],
            "missing_values": {},
            "duplicates": 0,
            "recommendations": []
        }
        
        try:
            # Check for empty dataframe
            if df.empty:
                quality_report["issues"].append("DataFrame is empty")
                quality_report["overall_score"] = 0
                return quality_report
            
            # Check missing values
            missing = df.isnull().sum()
            missing_pct = (missing / len(df) * 100).round(2)
            
            for col in df.columns:
                pct = missing_pct[col]
                if pct > 0:
                    quality_report["missing_values"][col] = {
                        "count": int(missing[col]),
                        "percentage": float(pct)
                    }
                    if pct > 50:
                        quality_report["issues"].append(f"Column '{col}' has {pct}% missing values")
                        quality_report["overall_score"] -= min(pct * 0.5, 20)
            
            # Check for duplicates
            try:
                duplicates = df.duplicated().sum()
                if duplicates > 0:
                    quality_report["duplicates"] = int(duplicates)
                    quality_report["issues"].append(f"Found {duplicates} duplicate rows")
                    quality_report["overall_score"] -= min(duplicates / len(df) * 100, 10)
            except Exception as e:
                logger.debug(f"Could not check duplicates: {e}")
            
            # Generate recommendations
            if quality_report["missing_values"]:
                quality_report["recommendations"].append("Consider handling missing values before analysis")
            
            if quality_report["duplicates"] > 0:
                quality_report["recommendations"].append("Consider removing duplicate rows")
            
            if not quality_report["recommendations"]:
                quality_report["recommendations"].append("Data quality is acceptable. Proceed with analysis.")
            
            quality_report["overall_score"] = max(0, quality_report["overall_score"])
            
        except Exception as e:
            logger.error(f"Error in quality assessment: {e}")
            quality_report["issues"].append(f"Quality assessment incomplete: {str(e)}")
        
        return quality_report
    
    @staticmethod
    def prepare_for_storage(df: pd.DataFrame) -> Dict[str, Any]:
        """Prepare dataframe for JSON storage in database"""
        try:
            # Convert dataframe to JSON-serializable format
            df_copy = df.copy()
            
            # Handle different data types
            for col in df_copy.columns:
                try:
                    if pd.api.types.is_datetime64_any_dtype(df_copy[col]):
                        df_copy[col] = df_copy[col].astype(str).replace('NaT', '')
                    elif pd.api.types.is_numeric_dtype(df_copy[col]):
                        df_copy[col] = df_copy[col].fillna(0)
                    else:
                        df_copy[col] = df_copy[col].fillna('').astype(str)
                except Exception as e:
                    logger.debug(f"Could not process column {col} for storage: {e}")
                    df_copy[col] = df_copy[col].astype(str)
            
            # Convert to records format
            data_dict = df_copy.to_dict(orient='records')
            
            return {
                "data": data_dict,
                "columns": df.columns.tolist(),
                "dtypes": {col: str(df[col].dtype) for col in df.columns},
                "shape": df.shape
            }
        except Exception as e:
            logger.error(f"Error preparing data for storage: {e}")
            return {
                "data": [],
                "columns": df.columns.tolist() if hasattr(df, 'columns') else [],
                "dtypes": {},
                "shape": df.shape if hasattr(df, 'shape') else (0, 0)
            }
    
    @staticmethod
    def aggregate_financial_metrics(df: pd.DataFrame, group_by: Optional[str] = None) -> pd.DataFrame:
        """Aggregate financial metrics with common calculations"""
        try:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            
            if not numeric_cols:
                return pd.DataFrame()
            
            if group_by and group_by in df.columns:
                # Group by specified column
                aggregated = df.groupby(group_by)[numeric_cols].agg([
                    'sum', 'mean', 'std', 'min', 'max', 'count'
                ]).round(2)
            else:
                # Overall aggregation
                aggregated = df[numeric_cols].agg([
                    'sum', 'mean', 'std', 'min', 'max', 'count'
                ]).round(2)
            
            # Replace any NaN values
            aggregated = aggregated.fillna(0)
            
            return aggregated
        except Exception as e:
            logger.warning(f"Could not aggregate metrics: {e}")
            return pd.DataFrame()