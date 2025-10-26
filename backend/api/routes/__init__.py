# Import all route modules here to make them discoverable
from .ingestion import router as ingestion_router
from .query import router as query_router
from .schema import router as schema_router

# List of all route modules for easy importing in main.py
__all__ = [
    'ingestion_router',
    'query_router',
    'schema_router'
]
