from pydantic import BaseModel, HttpUrl, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class DatabaseType(str, Enum):
    POSTGRES = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    ORACLE = "oracle"
    SQLSERVER = "mssql"

class DatabaseConnection(BaseModel):
    """Model for database connection details."""
    connection_string: str = Field(
        ...,
        description="Database connection string (e.g., postgresql://user:password@localhost:5432/dbname)"
    )
    name: Optional[str] = Field(
        None,
        description="Optional name for this database connection"
    )
    db_type: Optional[DatabaseType] = Field(
        None,
        description="Database type (auto-detected if not provided)"
    )
    schema_name: Optional[str] = Field(
        None,
        description="Schema name to analyze (defaults to public/None for default schema)"
    )

class DocumentUploadResponse(BaseModel):
    """Response model for document uploads."""
    status: str = Field(..., description="Upload status (processing, completed, failed)")
    message: str = Field(..., description="Status message")
    job_id: str = Field(..., description="Unique ID for tracking the upload job")
    status_url: str = Field(..., description="URL to check upload status")
    uploaded_files: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="List of uploaded files with their status"
    )

class IngestionStatus(BaseModel):
    """Model for ingestion job status."""
    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Current status (processing, completed, failed)")
    type: str = Field(..., description="Type of ingestion (database, documents)")
    start_time: datetime = Field(..., description="When the job started")
    end_time: Optional[datetime] = Field(None, description="When the job completed/failed")
    progress: Optional[str] = Field(None, description="Progress percentage or status")
    total_files: Optional[int] = Field(None, description="Total number of files to process")
    processed_files: Optional[int] = Field(None, description="Number of files processed")
    successful_files: Optional[int] = Field(None, description="Number of successfully processed files")
    failed_files: Optional[int] = Field(None, description="Number of files that failed to process")
    documents: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="List of documents with processing status"
    )
    error: Optional[str] = Field(None, description="Error message if the job failed")
    details: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional details about the job"
    )

class DocumentMetadata(BaseModel):
    """Metadata for an uploaded document."""
    document_id: str = Field(..., description="Unique document identifier")
    original_name: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Path to the stored file")
    file_type: str = Field(..., description="MIME type of the file")
    file_size: int = Field(..., description="File size in bytes")
    status: str = Field(..., description="Processing status")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional metadata extracted from the document"
    )

class DatabaseSchema(BaseModel):
    """Model for database schema information."""
    connection_id: str = Field(..., description="ID of the database connection")
    schema_name: str = Field(..., description="Name of the database schema")
    tables: List[Dict[str, Any]] = Field(..., description="List of tables in the schema")
    relationships: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Relationships between tables"
    )
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional schema metadata"
    )

class IngestionResult(BaseModel):
    """Result of a data ingestion process."""
    job_id: str = Field(..., description="Unique job identifier")
    type: str = Field(..., description="Type of ingestion (database, documents)")
    status: str = Field(..., description="Final status (success, partial_success, failed)")
    start_time: datetime = Field(..., description="When the job started")
    end_time: datetime = Field(..., description="When the job completed")
    duration_seconds: float = Field(..., description="Total processing time in seconds")
    stats: Dict[str, Any] = Field(
        default_factory=dict,
        description="Statistics about the ingestion process"
    )
    errors: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of errors that occurred during processing"
    )
    warnings: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of non-fatal warnings"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional metadata about the ingestion"
    )

# Response models for API endpoints
class DatabaseConnectionResponse(BaseModel):
    """Response model for database connection operations."""
    status: str = Field(..., description="Connection status")
    message: str = Field(..., description="Status message")
    connection_id: Optional[str] = Field(None, description="Unique connection ID")
    schema_info: Optional[Dict[str, Any]] = Field(
        None,
        description="Schema information if connection was successful"
    )
    error: Optional[str] = Field(None, description="Error details if connection failed")

class DocumentProcessingResult(BaseModel):
    """Result of document processing."""
    document_id: str = Field(..., description="Unique document identifier")
    status: str = Field(..., description="Processing status")
    pages_processed: Optional[int] = Field(None, description="Number of pages processed")
    entities_extracted: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="Entities extracted from the document"
    )
    text: Optional[str] = Field(None, description="Extracted text content")
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional processing metadata"
    )
