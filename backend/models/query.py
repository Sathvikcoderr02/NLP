from pydantic import BaseModel, Field, HttpUrl
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from enum import Enum

class QueryType(str, Enum):
    """Types of queries supported by the system."""
    SQL = "sql"
    DOCUMENT = "document"
    HYBRID = "hybrid"
    AGGREGATION = "aggregation"
    SEARCH = "search"
    UNKNOWN = "unknown"

class QueryStatus(str, Enum):
    """Possible statuses of a query execution."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"

class QueryRequest(BaseModel):
    """Model for query requests."""
    query: str = Field(..., description="The natural language or SQL query")
    query_type: Optional[QueryType] = Field(
        None,
        description="Type of query (auto-detected if not provided)"
    )
    parameters: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Query parameters for parameterized queries"
    )
    limit: Optional[int] = Field(
        100,
        description="Maximum number of results to return",
        ge=1,
        le=1000
    )
    offset: Optional[int] = Field(
        0,
        description="Pagination offset",
        ge=0
    )
    include_explanation: Optional[bool] = Field(
        False,
        description="Whether to include an explanation of the query"
    )
    include_sql: Optional[bool] = Field(
        False,
        description="Whether to include the generated SQL (if applicable)"
    )
    use_cache: Optional[bool] = Field(
        True,
        description="Whether to use cached results if available"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional metadata for the query"
    )

class QueryResult(BaseModel):
    """Base model for query results."""
    query_id: str = Field(..., description="Unique identifier for the query")
    status: QueryStatus = Field(..., description="Status of the query execution")
    query_type: QueryType = Field(..., description="Type of the query")
    execution_time_ms: float = Field(..., description="Execution time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    result_count: int = Field(0, description="Number of results returned")
    error: Optional[str] = Field(None, description="Error message if the query failed")
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the query execution"
    )

class SQLQueryResult(QueryResult):
    """Model for SQL query results."""
    columns: List[str] = Field(..., description="Column names")
    rows: List[Dict[str, Any]] = Field(..., description="Query results as rows")
    sql: Optional[str] = Field(None, description="The executed SQL query")
    row_count: int = Field(..., description="Total number of rows returned")
    truncated: bool = Field(
        False,
        description="Whether the results were truncated due to pagination"
    )

class DocumentSearchResult(QueryResult):
    """Model for document search results."""
    documents: List[Dict[str, Any]] = Field(
        ...,
        description="List of matching documents"
    )
    highlights: Optional[Dict[str, List[str]]] = Field(
        None,
        description="Highlighted text fragments from the documents"
    )
    search_query: Optional[Dict[str, Any]] = Field(
        None,
        description="The search query that was executed"
    )

class HybridQueryResult(QueryResult):
    """Model for hybrid query results (combining SQL and document search)."""
    sql_results: Optional[SQLQueryResult] = Field(
        None,
        description="Results from the SQL query portion"
    )
    document_results: Optional[DocumentSearchResult] = Field(
        None,
        description="Results from the document search portion"
    )
    combined_results: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="Combined and ranked results from both sources"
    )

class QueryExplanation(BaseModel):
    """Explanation of how a query was processed."""
    query: str = Field(..., description="The original query")
    query_type: QueryType = Field(..., description="Type of the query")
    steps: List[str] = Field(
        ...,
        description="Steps taken to process the query"
    )
    generated_sql: Optional[str] = Field(
        None,
        description="Generated SQL (if applicable)"
    )
    query_plan: Optional[Dict[str, Any]] = Field(
        None,
        description="Execution plan details"
    )
    optimizations: List[str] = Field(
        default_factory=list,
        description="Optimizations applied to the query"
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Any warnings generated during processing"
    )

class QueryHistoryItem(BaseModel):
    """Model for query history items."""
    query_id: str = Field(..., description="Unique identifier for the query")
    query: str = Field(..., description="The original query")
    query_type: QueryType = Field(..., description="Type of the query")
    timestamp: datetime = Field(..., description="When the query was executed")
    execution_time_ms: float = Field(..., description="Execution time in milliseconds")
    result_count: int = Field(..., description="Number of results returned")
    user_id: Optional[str] = Field(None, description="ID of the user who executed the query")
    status: QueryStatus = Field(..., description="Status of the query execution")
    error: Optional[str] = Field(None, description="Error message if the query failed")
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the query"
    )

class QuerySuggestion(BaseModel):
    """Model for query suggestions."""
    text: str = Field(..., description="Suggested query text")
    score: Optional[float] = Field(
        None,
        description="Relevance score of the suggestion"
    )
    type: Optional[QueryType] = Field(
        None,
        description="Type of the suggested query"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional metadata about the suggestion"
    )

class QueryValidationResult(BaseModel):
    """Result of query validation."""
    is_valid: bool = Field(..., description="Whether the query is valid")
    errors: List[str] = Field(
        default_factory=list,
        description="List of validation errors"
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="List of non-blocking warnings"
    )
    suggestions: List[QuerySuggestion] = Field(
        default_factory=list,
        description="Suggested improvements to the query"
    )
    estimated_cost: Optional[float] = Field(
        None,
        description="Estimated cost/complexity of the query"
    )
    estimated_rows: Optional[int] = Field(
        None,
        description="Estimated number of rows the query will return"
    )

class QueryResponse(BaseModel):
    """Generic response model for query API endpoints."""
    success: bool = Field(..., description="Whether the request was successful")
    data: Optional[Union[Dict[str, Any], List[Dict[str, Any]]]] = Field(
        None,
        description="Response data"
    )
    error: Optional[str] = Field(None, description="Error message if the request failed")
    execution_time_ms: float = Field(..., description="Request processing time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the response"
    )
