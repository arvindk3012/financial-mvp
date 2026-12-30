from sqlalchemy import UniqueConstraint, ForeignKey, Column, Integer, String, Text, DateTime, JSON, Float
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class FileUpload(Base):
    """Model for tracking uploaded files"""
    __tablename__ = 'file_uploads'
    
    id = Column(Integer, primary_key=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(Integer)
    upload_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default='uploaded')
    error_message = Column(Text)
    
class AnalysisResult(Base):
    """Model for storing analysis results"""
    __tablename__ = 'analysis_results'
    
    id = Column(Integer, primary_key=True)
    file_upload_id = Column(Integer, nullable=False)
    analysis_type = Column(String(100), nullable=False)
    prompt_used = Column(Text)
    raw_response = Column(Text)
    parsed_insights = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    processing_time = Column(Float)
    tokens_used = Column(Integer)
    cost_estimate = Column(Float)
    
class ProcessedData(Base):
    """Model for storing processed financial data"""
    __tablename__ = 'processed_data'
    
    id = Column(Integer, primary_key=True)
    file_upload_id = Column(Integer, nullable=False)
    data_type = Column(String(100))
    processed_data = Column(JSON)
    summary_stats = Column(JSON)
    data_quality_score = Column(Float)
    processing_date = Column(DateTime, default=datetime.utcnow)
    
class UserSession(Base):
    """Model for tracking user sessions"""
    __tablename__ = 'user_sessions'
    
    id = Column(Integer, primary_key=True)
    session_id = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow)
    total_analyses = Column(Integer, default=0)
    total_files_processed = Column(Integer, default=0)


class UploadScope(Base):
    """Only explicitly assigned uploads are visible in operator history."""
    __tablename__ = 'upload_scopes'
    file_upload_id = Column(Integer, ForeignKey('file_uploads.id'), primary_key=True)
    scope = Column(String(255), nullable=False, index=True)


class ReportVersion(Base):
    """An approved snapshot. Corrections append a new version."""
    __tablename__ = 'inr_report_versions'
    id = Column(Integer, primary_key=True)
    scope = Column(String(255), nullable=False, index=True)
    digest = Column(String(64), nullable=False)
    reviewer = Column(String(128), nullable=False)
    approved_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    snapshot = Column(JSON, nullable=False)
    __table_args__ = (UniqueConstraint('scope', 'digest'),)


class BusinessProfile(Base):
    __tablename__ = 'pilot_business_profiles'
    scope = Column(String(255), primary_key=True)
    settings = Column(JSON, nullable=False)


class Member(Base):
    __tablename__ = 'pilot_members'
    scope = Column(String(255), primary_key=True)
    username = Column(String(80), primary_key=True)
    password_hash = Column(String(80), nullable=False)
    role = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False)


class Delivery(Base):
    __tablename__ = 'pilot_deliveries'
    id = Column(Integer, primary_key=True)
    scope = Column(String(255), nullable=False, index=True)
    version = Column(Integer, ForeignKey('inr_report_versions.id'), nullable=False)
    recipient = Column(String(254), nullable=False)
    due = Column(DateTime, nullable=False, index=True)
    status = Column(String(20), nullable=False)
    __table_args__ = (UniqueConstraint('scope', 'version', 'recipient', 'due'),)
