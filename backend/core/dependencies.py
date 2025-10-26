"""Dependency injection setup for the application."""
from typing import Generator
from fastapi import Depends
from sqlalchemy.orm import Session
from contextlib import contextmanager

from ..services.schema_discovery import SchemaDiscovery
from ..services.document_processor import DocumentProcessor
from .config import settings
from .database import SessionLocal

# Global instances (singletons)
_schema_discovery = None
_document_processor = None

def get_db() -> Generator:
    """Dependency for getting database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_schema_discovery() -> SchemaDiscovery:
    """Get or create a SchemaDiscovery instance."""
    global _schema_discovery
    if _schema_discovery is None:
        _schema_discovery = SchemaDiscovery(settings.DATABASE_URL)
    return _schema_discovery

def get_document_processor() -> DocumentProcessor:
    """Get or create a DocumentProcessor instance."""
    global _document_processor
    if _document_processor is None:
        _document_processor = DocumentProcessor(
            model_name=settings.EMBEDDING_MODEL,
            cache_dir=settings.CACHE_DIR
        )
    return _document_processor

# Dependencies for FastAPI route functions
class Dependencies:
    """Container for all dependencies used in the application."""
    
    @staticmethod
    def get_db() -> Generator[Session, None, None]:
        return get_db()
    
    @staticmethod
    def get_schema_discovery() -> SchemaDiscovery:
        return get_schema_discovery()
    
    @staticmethod
    def get_document_processor() -> DocumentProcessor:
        return get_document_processor()

# For easier imports
Deps = Dependencies()
