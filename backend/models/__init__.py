# Import all models to make them available when importing from models package
from .base import BaseMixin, Document, Employee, QueryHistory
from .ingestion import (
    DatabaseConnection,
    DocumentUploadResponse,
    IngestionStatus,
    DocumentMetadata,
    DatabaseSchema,
    IngestionResult,
    DatabaseConnectionResponse,
    DocumentProcessingResult
)
from .query import (
    QueryType,
    QueryStatus,
    QueryRequest,
    SQLQueryResult,
    DocumentSearchResult,
    HybridQueryResult,
    QueryResult,
    QueryExplanation,
    QueryHistoryItem,
    QuerySuggestion,
    QueryValidationResult,
    QueryResponse
)
from .schema import (
    ColumnType,
    ConstraintType,
    RelationshipType,
    ColumnInfo,
    ConstraintInfo,
    IndexInfo,
    RelationshipInfo,
    TableInfo,
    SchemaInfo,
    SchemaDiff,
    SchemaValidationResult
)

# Re-export all models for easier importing
__all__ = [
    # Base models
    'BaseMixin', 'Document', 'Employee', 'QueryHistory',
    
    # Ingestion models
    'DatabaseConnection', 'DocumentUploadResponse', 'IngestionStatus',
    'DocumentMetadata', 'DatabaseSchema', 'IngestionResult',
    'DatabaseConnectionResponse', 'DocumentProcessingResult',
    
    # Query models
    'QueryType', 'QueryStatus', 'QueryRequest', 'SQLQueryResult',
    'DocumentSearchResult', 'HybridQueryResult', 'QueryResult',
    'QueryExplanation', 'QueryHistoryItem', 'QuerySuggestion',
    'QueryValidationResult', 'QueryResponse',
    
    # Schema models
    'ColumnType', 'ConstraintType', 'RelationshipType', 'ColumnInfo',
    'ConstraintInfo', 'IndexInfo', 'RelationshipInfo', 'TableInfo',
    'SchemaInfo', 'SchemaDiff', 'SchemaValidationResult'
]
