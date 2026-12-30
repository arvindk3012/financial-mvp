import PyPDF2
import pdfplumber
import pandas as pd
import re
from typing import Dict, Any, List, Optional
import logging
import tabula
from datetime import datetime

logger = logging.getLogger(__name__)

class PDFProcessor:
    """Service for extracting financial data from PDF files"""
    
    def __init__(self):
        self.table_extraction_methods = ['pdfplumber', 'tabula', 'regex']
        
    def process_pdf(self, file_content, filename: str) -> Dict[str, Any]:
        """
        Process PDF file and extract financial data
        
        Args:
            file_content: PDF file content
            filename: Name of the PDF file
            
        Returns:
            Dictionary containing extracted data
        """
        try:
            results = {
                "filename": filename,
                "extracted_text": "",
                "tables": [],
                "financial_data": None,
                "metadata": {},
                "extraction_method": None,
                "success": False
            }
            
            # Extract metadata
            results["metadata"] = self._extract_metadata(file_content)
            
            # Try different extraction methods
            for method in self.table_extraction_methods:
                try:
                    if method == 'pdfplumber':
                        extracted = self._extract_with_pdfplumber(file_content)
                    elif method == 'tabula':
                        extracted = self._extract_with_tabula(file_content)
                    else:
                        extracted = self._extract_with_regex(file_content)
                    
                    if extracted and (extracted.get('tables') or extracted.get('data') is not None):
                        results.update(extracted)
                        results["extracted_text"] = extracted.get("text", "")
                        results["extraction_method"] = method
                        results["success"] = True
                        break
                        
                except Exception as e:
                    logger.debug(f"Method {method} failed: {e}")
                    continue
            
            # Post-process extracted data
            if results["success"]:
                results["financial_data"] = self._identify_financial_data(results)
                if not results["tables"] and isinstance(results.get("data"), pd.DataFrame):
                    results["financial_data"] = results["data"]
                results["summary"] = self._create_summary(results)
            
            return results
            
        except Exception as e:
            logger.error(f"PDF processing failed: {e}")
            raise
    
    def _extract_metadata(self, file_content) -> Dict[str, Any]:
        """Extract PDF metadata"""
        try:
            file_content.seek(0)
            reader = PyPDF2.PdfReader(file_content)
            
            metadata = {
                "pages": len(reader.pages),
                "encrypted": reader.is_encrypted,
            }
            
            if reader.metadata:
                metadata.update({
                    "title": reader.metadata.get('/Title', ''),
                    "author": reader.metadata.get('/Author', ''),
                    "creation_date": str(reader.metadata.get('/CreationDate', '')),
                    "modification_date": str(reader.metadata.get('/ModDate', ''))
                })
            
            return metadata
            
        except Exception as e:
            logger.error(f"Metadata extraction failed: {e}")
            return {"pages": 0, "error": str(e)}
    
    def _extract_with_pdfplumber(self, file_content) -> Dict[str, Any]:
        """Extract tables using pdfplumber"""
        file_content.seek(0)
        extracted_data = {
            "tables": [],
            "text": "",
            "data": None
        }
        
        with pdfplumber.open(file_content) as pdf:
            all_tables = []
            all_text = []
            
            for i, page in enumerate(pdf.pages):
                # Extract text
                page_text = page.extract_text()
                if page_text:
                    all_text.append(f"--- Page {i+1} ---\n{page_text}")
                
                # Extract tables
                tables = page.extract_tables()
                for j, table in enumerate(tables):
                    if table and len(table) > 1:  # At least header + 1 row
                        # Convert to DataFrame
                        df = pd.DataFrame(table[1:], columns=table[0])
                        df = self._clean_dataframe(df)
                        
                        all_tables.append({
                            "page": i + 1,
                            "table_index": j,
                            "dataframe": df,
                            "rows": len(df),
                            "columns": len(df.columns)
                        })
            
            extracted_data["text"] = "\n\n".join(all_text)
            extracted_data["tables"] = all_tables
            
            # Combine all tables into one if they have similar structure
            if all_tables:
                combined_df = self._combine_similar_tables(all_tables)
                if combined_df is not None:
                    extracted_data["data"] = combined_df
            
            return extracted_data
    
    def _extract_with_tabula(self, file_content) -> Dict[str, Any]:
        """Extract tables using tabula-py"""
        try:
            file_content.seek(0)
            
            # Extract all tables
            tables = tabula.read_pdf(
                file_content,
                pages='all',
                multiple_tables=True,
                lattice=True,  # Try lattice-based extraction first
                pandas_options={'header': None}
            )
            
            if not tables:
                # Try stream-based extraction
                tables = tabula.read_pdf(
                    file_content,
                    pages='all',
                    multiple_tables=True,
                    stream=True,
                    pandas_options={'header': None}
                )
            
            extracted_data = {
                "tables": [],
                "data": None
            }
            
            for i, df in enumerate(tables):
                if not df.empty:
                    df = self._clean_dataframe(df)
                    extracted_data["tables"].append({
                        "table_index": i,
                        "dataframe": df,
                        "rows": len(df),
                        "columns": len(df.columns)
                    })
            
            # Combine tables if possible
            if extracted_data["tables"]:
                combined_df = self._combine_similar_tables(extracted_data["tables"])
                if combined_df is not None:
                    extracted_data["data"] = combined_df
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"Tabula extraction failed: {e}")
            return {"tables": [], "data": None}
    
    def _extract_with_regex(self, file_content) -> Dict[str, Any]:
        """Extract financial data using regex patterns"""
        file_content.seek(0)
        
        try:
            # Extract text from all pages
            reader = PyPDF2.PdfReader(file_content)
            all_text = ""
            
            for page in reader.pages:
                all_text += (page.extract_text() or "") + "\n"
            
            # Define regex patterns for financial data
            patterns = {
                'currency_amounts': r'\$[\d,]+\.?\d*|\d+\.\d{2}',
                'percentages': r'\d+\.?\d*%',
                'dates': r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\w+ \d{1,2}, \d{4}',
                'account_names': r'(?:Revenue|Income|Expense|Asset|Liability|Equity)[\w\s]*:',
                'financial_terms': r'(?:Total|Net|Gross|Operating|EBITDA|Margin|Profit|Loss)[\w\s]*:'
            }
            
            extracted_values = {}
            for name, pattern in patterns.items():
                matches = re.findall(pattern, all_text, re.IGNORECASE)
                if matches:
                    extracted_values[name] = matches
            
            # Try to structure the data
            structured_data = self._structure_regex_data(all_text, extracted_values)
            
            return {
                "text": all_text,
                "extracted_values": extracted_values,
                "data": structured_data,
                "tables": []
            }
            
        except Exception as e:
            logger.error(f"Regex extraction failed: {e}")
            return {"tables": [], "data": None}
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean extracted dataframe"""
        # Remove empty rows and columns
        df = df.dropna(how='all', axis=0).dropna(how='all', axis=1)
        
        # Reset index
        df = df.reset_index(drop=True)
        
        # Clean column names
        if not df.empty:
            # Check if first row should be header
            if all(isinstance(val, str) for val in df.iloc[0].dropna()):
                df.columns = df.iloc[0]
                df = df[1:].reset_index(drop=True)
            
            # Clean column names
            df.columns = [str(col).strip() for col in df.columns]
            
            # Replace NaN column names
            unnamed_count = 0
            new_columns = []
            for col in df.columns:
                if pd.isna(col) or col == 'nan' or col == '':
                    new_columns.append(f'Column_{unnamed_count}')
                    unnamed_count += 1
                else:
                    new_columns.append(col)
            df.columns = new_columns
        
        return df
    
    def _combine_similar_tables(self, tables: List[Dict]) -> Optional[pd.DataFrame]:
        """Combine tables with similar structure"""
        if not tables:
            return None
        
        # Group tables by column count
        column_groups = {}
        for table in tables:
            df = table['dataframe']
            col_count = len(df.columns)
            if col_count not in column_groups:
                column_groups[col_count] = []
            column_groups[col_count].append(df)
        
        # Find the most common column count
        most_common_count = max(column_groups.keys(), key=lambda k: len(column_groups[k]))
        
        # Combine tables with the most common structure
        if len(column_groups[most_common_count]) > 1:
            combined = pd.concat(column_groups[most_common_count], ignore_index=True)
            return combined
        elif column_groups[most_common_count]:
            return column_groups[most_common_count][0]
        
        return None
    
    def _identify_financial_data(self, results: Dict[str, Any]) -> Optional[pd.DataFrame]:
        """Identify and extract financial data from results"""
        financial_df = None
        
        # Check tables for financial data
        for table_info in results.get('tables', []):
            df = table_info['dataframe']
            
            # Check if table contains financial keywords
            financial_keywords = ['revenue', 'income', 'expense', 'profit', 'loss', 
                                 'asset', 'liability', 'equity', 'cash', 'total']
            
            # Check column names
            columns_lower = [str(col).lower() for col in df.columns]
            has_financial_cols = any(keyword in col for keyword in financial_keywords 
                                   for col in columns_lower)
            
            if has_financial_cols:
                # Try to convert numeric columns
                for col in df.columns:
                    try:
                        # Remove currency symbols and convert to numeric
                        df[col] = df[col].astype(str).str.replace(',', '')
                        df[col] = pd.to_numeric(df[col], errors='ignore')
                    except:
                        pass
                
                financial_df = df
                break
        
        # If no financial table found, try to create from extracted values
        if financial_df is None and results.get('extracted_values'):
            financial_df = self._create_dataframe_from_values(results['extracted_values'])
        
        return financial_df
    
    def _structure_regex_data(self, text: str, extracted_values: Dict) -> Optional[pd.DataFrame]:
        """Structure regex-extracted data into a dataframe"""
        # This is a simplified version - would need more sophisticated parsing
        lines = text.split('\n')
        data_rows = []
        
        for line in lines:
            # Look for lines with financial data pattern
            if any(term in line.lower() for term in ['total', 'revenue', 'expense', 'profit']):
                # Extract label and value
                parts = re.split(r'[:=]', line)
                if len(parts) >= 2:
                    label = parts[0].strip()
                    value_match = re.search(r'\$?[\d,]+\.?\d*', parts[1])
                    if value_match:
                        value = value_match.group().replace(',', '')
                        try:
                            value = float(value)
                            data_rows.append({'Item': label, 'Amount': value})
                        except:
                            pass
        
        if data_rows:
            return pd.DataFrame(data_rows)
        return None
    
    def _create_dataframe_from_values(self, extracted_values: Dict) -> Optional[pd.DataFrame]:
        """Create a simple dataframe from extracted values"""
        # This would need to be customized based on the PDF structure
        data = {
            'Type': [],
            'Value': []
        }
        
        if 'currency_amounts' in extracted_values:
            for amount in extracted_values['currency_amounts'][:10]:  # Limit to first 10
                data['Type'].append('Amount')
                data['Value'].append(amount)
        
        if data['Type']:
            return pd.DataFrame(data)
        return None
    
    def _create_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary of extracted data"""
        summary = {
            "pages": results['metadata'].get('pages', 0),
            "tables_found": len(results.get('tables', [])),
            "extraction_method": results.get('extraction_method', 'none'),
            "has_financial_data": results.get('financial_data') is not None
        }
        
        if results.get('financial_data') is not None:
            df = results['financial_data']
            summary['data_shape'] = df.shape
            summary['numeric_columns'] = df.select_dtypes(include=['number']).columns.tolist()
        
        return summary
