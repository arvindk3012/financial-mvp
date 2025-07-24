import pandas as pd
from typing import Tuple, List, Optional
import logging

logger = logging.getLogger(__name__)

class FileValidator:
    """Validates uploaded files"""
    
    ALLOWED_EXTENSIONS = {'.csv', '.xlsx', '.xls'}
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    
    @staticmethod
    def validate_file(file, filename: str) -> Tuple[bool, Optional[str]]:
        """
        Validate uploaded file
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check file extension
        extension = '.' + filename.split('.')[-1].lower()
        if extension not in FileValidator.ALLOWED_EXTENSIONS:
            return False, f"File type {extension} not supported. Please upload CSV or Excel files."
        
        # Check file size
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > FileValidator.MAX_FILE_SIZE:
            return False, f"File size ({file_size / 1024 / 1024:.1f}MB) exceeds maximum allowed size (50MB)"
        
        # Try to read the file
        try:
            if extension == '.csv':
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
            
            # Check if file is empty
            if df.empty:
                return False, "File is empty"
            
            # Check minimum columns
            if len(df.columns) < 2:
                return False, "File must contain at least 2 columns"
            
            file.seek(0)  # Reset for actual processing
            return True, None
            
        except Exception as e:
            logger.error(f"File validation error: {str(e)}")
            return False, f"Could not read file: {str(e)}"
    
    @staticmethod
    def validate_columns(df: pd.DataFrame, required_columns: List[str]) -> Tuple[bool, Optional[str]]:
        """Check if dataframe has required columns"""
        missing_columns = set(required_columns) - set(df.columns)
        
        if missing_columns:
            return False, f"Missing required columns: {', '.join(missing_columns)}"
        
        return True, None
    
    @staticmethod
    def validate_data_types(df: pd.DataFrame) -> List[str]:
        """Validate and suggest data type corrections"""
        suggestions = []
        
        for col in df.columns:
            # Check if numeric column has non-numeric values
            if df[col].dtype == 'object':
                try:
                    pd.to_numeric(df[col], errors='raise')
                    suggestions.append(f"Column '{col}' could be converted to numeric")
                except:
                    pass
                
                # Check if it could be a date
                try:
                    pd.to_datetime(df[col], errors='raise')
                    suggestions.append(f"Column '{col}' appears to be a date column")
                except:
                    pass
        
        return suggestions