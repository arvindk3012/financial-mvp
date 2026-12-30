from typing import List,Dict, Any, Optional
import logging
from datetime import datetime
from services.openai_service import OpenAIService
from services.data_processor import DataProcessor
from database.models import UploadScope, FileUpload, AnalysisResult, ProcessedData
from database.connection import db_connection
import json

logger = logging.getLogger(__name__)

class AnalysisService:
    """Orchestrates the analysis workflow"""
    
    def __init__(self):
        self.openai_service = None
        self.data_processor = DataProcessor()
    
    def save_result(self, scope, filename, kind, result, summary):
        """Persist a completed UI result without repeating the provider call."""
        if not scope:
            raise ValueError("Missing history scope")
        with db_connection.get_session() as db, db.begin():
            upload = FileUpload(filename=filename, file_type=filename.split('.')[-1],
                                status='processed')
            db.add(upload)
            db.flush()
            db.add(UploadScope(file_upload_id=upload.id, scope=scope))
            db.add(ProcessedData(file_upload_id=upload.id, data_type=kind,
                                 summary_stats=json.loads(json.dumps(summary, default=str))))
            body = result['analysis']
            record = AnalysisResult(
                file_upload_id=upload.id, analysis_type=kind, raw_response=body,
                parsed_insights=self._parse_insights(body),
                processing_time=result.get('processing_time', 0),
                tokens_used=result.get('tokens_used', 0),
                cost_estimate=result.get('cost_estimate', 0))
            db.add(record)
            db.flush()
            return record.id

    def perform_analysis(
        self, 
        file_content, 
        filename: str, 
        analysis_type: str,
        session_id: str,
        custom_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Main analysis workflow
        
        Args:
            file_content: Uploaded file content
            filename: Name of the file
            analysis_type: Type of analysis to perform
            session_id: User session ID
            custom_prompt: Optional custom analysis prompt
            
        Returns:
            Complete analysis results
        """
        session = db_connection.get_session()
        
        try:
            # Step 1: Process the file
            logger.info(f"Processing file: {filename}")
            processed_data = self.data_processor.process_file(file_content, filename)
            
            # Step 4: Perform AI analysis
            logger.info(f"Performing {analysis_type} analysis")
            ai_results = (self.openai_service or OpenAIService()).analyze_financial_data(
                processed_data['summary'],
                analysis_type,
                custom_prompt
            )
            
            if not session_id:
                raise ValueError("Missing history scope")
            # Step 2: Save file upload record
            file_upload = FileUpload(
                filename=filename,
                file_type=filename.split('.')[-1],
                file_size=len(str(file_content)),
                status='processed'
            )
            session.add(file_upload)
            session.flush()
            session.add(UploadScope(file_upload_id=file_upload.id, scope=session_id))
            
            # Step 3: Save processed data
            processed_record = ProcessedData(
                file_upload_id=file_upload.id,
                data_type='financial',
                processed_data=json.dumps(self.data_processor.prepare_for_storage(processed_data['dataframe'])),  # Ensure JSON string
                summary_stats=json.dumps(processed_data['summary']),
                data_quality_score=processed_data['quality_report']['overall_score']
            )
            session.add(processed_record)
            
            # Step 5: Save analysis results
            if ai_results['success']:
                analysis_record = AnalysisResult(
                    file_upload_id=file_upload.id,
                    analysis_type=analysis_type,
                    prompt_used=ai_results.get('prompt_used', ''),
                    raw_response=ai_results['analysis'],
                    parsed_insights=self._parse_insights(ai_results['analysis']),
                    processing_time=ai_results['processing_time'],
                    tokens_used=ai_results.get('tokens_used', 0),
                    cost_estimate=ai_results.get('cost_estimate', 0)
                )
                session.add(analysis_record)
            
            session.commit()
            
            # Step 6: Compile final results
            return {
                "success": True,
                "file_id": file_upload.id,
                "analysis_id": analysis_record.id if ai_results['success'] else None,
                "processed_data": processed_data,
                "ai_analysis": ai_results,
                "quality_report": processed_data['quality_report'],
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            session.rollback()
            logger.error(f"Analysis failed: {str(e)}")
            
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        finally:
            session.close()
    
    def _parse_insights(self, analysis_text: str) -> Dict[str, Any]:
        """Parse AI analysis text into structured insights"""
        insights = {
            "sections": [],
            "key_findings": [],
            "recommendations": [],
            "metrics": {}
        }
        
        try:
            # Simple parsing logic - can be enhanced
            lines = analysis_text.split('\n')
            current_section = None
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Detect section headers (lines ending with :)
                if line.endswith(':') and len(line.split()) < 5:
                    current_section = line[:-1]
                    insights["sections"].append(current_section)
                
                # Detect key findings (lines starting with bullet points or numbers)
                elif line.startswith(('•', '-', '*', '1.', '2.', '3.')):
                    if 'recommendation' in line.lower():
                        insights["recommendations"].append(line)
                    else:
                        insights["key_findings"].append(line)
                
                # Detect metrics (lines containing numbers and %)
                elif '%' in line or any(char.isdigit() for char in line):
                    # Simple metric extraction
                    parts = line.split(':')
                    if len(parts) == 2:
                        insights["metrics"][parts[0].strip()] = parts[1].strip()
            
        except Exception as e:
            logger.error(f"Error parsing insights: {str(e)}")
        
        return insights
    
    def get_analysis_history(self, session_id: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Get analysis history"""
        session = db_connection.get_session()
        
        try:
            query = session.query(
                AnalysisResult,
                FileUpload
            ).join(
                FileUpload,
                AnalysisResult.file_upload_id == FileUpload.id
            ).join(UploadScope, UploadScope.file_upload_id == FileUpload.id
            ).filter(UploadScope.scope == session_id, UploadScope.scope != '').order_by(
                AnalysisResult.created_at.desc()
            ).limit(limit)
            
            history = []
            for analysis, file_upload in query:
                history.append({
                    "analysis_id": analysis.id,
                    "filename": file_upload.filename,
                    "analysis_type": analysis.analysis_type,
                    "created_at": analysis.created_at.isoformat(),
                    "processing_time": analysis.processing_time,
                    "cost_estimate": analysis.cost_estimate,
                    "insights_summary": self._summarize_insights(analysis.parsed_insights)
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Error fetching history: {str(e)}")
            return []
            
        finally:
            session.close()
    
    def _summarize_insights(self, insights: Dict[str, Any]) -> str:
        """Create a brief summary of insights"""
        if not insights:
            return "No insights available"
        
        summary_parts = []
        
        if insights.get('key_findings'):
            summary_parts.append(f"{len(insights['key_findings'])} key findings")
        
        if insights.get('recommendations'):
            summary_parts.append(f"{len(insights['recommendations'])} recommendations")
        
        if insights.get('metrics'):
            summary_parts.append(f"{len(insights['metrics'])} metrics identified")
        
        return ", ".join(summary_parts) if summary_parts else "Analysis completed"
    
    def get_analysis_details(self, analysis_id: int, session_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get detailed analysis results"""
        session = db_connection.get_session()
        
        try:
            analysis = session.query(AnalysisResult).join(
                UploadScope, UploadScope.file_upload_id == AnalysisResult.file_upload_id
            ).filter(AnalysisResult.id == analysis_id, UploadScope.scope == session_id,
                     UploadScope.scope != '').first()
            
            if not analysis:
                return None
            
            file_upload = session.query(FileUpload).filter_by(id=analysis.file_upload_id).first()
            processed_data = session.query(ProcessedData).filter_by(file_upload_id=analysis.file_upload_id).first()
            
            return {
                "analysis": {
                    "id": analysis.id,
                    "type": analysis.analysis_type,
                    "raw_response": analysis.raw_response,
                    "insights": analysis.parsed_insights,
                    "created_at": analysis.created_at.isoformat(),
                    "processing_time": analysis.processing_time,
                    "tokens_used": analysis.tokens_used,
                    "cost_estimate": analysis.cost_estimate
                },
                "file": {
                    "id": file_upload.id,
                    "filename": file_upload.filename,
                    "upload_date": file_upload.upload_date.isoformat()
                },
                "data": {
                    "summary_stats": processed_data.summary_stats if processed_data else None,
                    "quality_score": processed_data.data_quality_score if processed_data else None
                }
            }
            
        except Exception as e:
            logger.error(f"Error fetching analysis details: {str(e)}")
            return None
            
        finally:
            session.close()
