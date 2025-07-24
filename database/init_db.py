#!/usr/bin/env python3
"""
Database initialization script
Run this to create all tables
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import Base
from database.connection import db_connection
from sqlalchemy import text
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_database():
    """Initialize database tables"""
    try:
        # Create all tables
        Base.metadata.create_all(bind=db_connection.engine)
        logger.info("Database tables created successfully!")
        
        # Test connection
        session = db_connection.get_session()
        session.execute(text("SELECT 1"))
        session.close()
        logger.info("Database connection test successful!")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise

if __name__ == "__main__":
    print("Initializing database...")
    init_database()
    print("Database initialization complete!")