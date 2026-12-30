import os
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import logging

load_dotenv()

class DatabaseConnection:
    """Handles database connections and sessions"""
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize database connection"""
        try:
            # Build connection string
            db_url = URL.create(
                "postgresql+psycopg2", username=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD"), host=os.getenv("DB_HOST"),
                port=int(os.getenv("DB_PORT") or "5432"), database=os.getenv("DB_NAME")
            )
            self.engine = create_engine(
                db_url,
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20
            )
            
            # Create session factory
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logging.info("Database connection established successfully")
            
        except Exception as e:
            logging.error(f"Failed to connect to database: {str(e)}")
            raise
    
    def get_session(self):
        """Get a new database session"""
        if self.SessionLocal is None:
            self._initialize_connection()
        return self.SessionLocal()
    
    def close_connection(self):
        """Close database connection"""
        if self.engine:
            self.engine.dispose()
            logging.info("Database connection closed")

# Global database connection instance
db_connection = DatabaseConnection()
