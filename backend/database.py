"""
Database Configuration Module
Provides SQLAlchemy engine creation, session management, and Base definitions.
By default, it targets a PostgreSQL database via DATABASE_URL, but falls back 
gracefully to a local SQLite database for easy, immediate offline development.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Retrieve database connection string from environment context
# Defaulting to an inline local SQLite database if Postgres connection is undefined
DATABASE_URL = os.environ.get(
    "DATABASE_URL", 
    "sqlite:///./quant_scanner.db"
)

# SQLite-specific extra argument for thread handling
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

# Initialize engine
engine = create_engine(
    DATABASE_URL, 
    connect_args=connect_args,
    pool_pre_ping=True  # Automatically checks connection health before issuing queries
)

# Local session factory
SessionLocal = sessionmaker(
    autocommit=False, 
    autoflush=False, 
    bind=engine
)

# Declarative base model
Base = declarative_base()


def get_db():
    """
    FastAPI Dependency that yields a database session 
    and handles automatic cleanup/session closing.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
