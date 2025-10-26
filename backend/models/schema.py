from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from enum import Enum

class ColumnType(str, Enum):
    """Supported column data types."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATETIME = "datetime"
    DATE = "date"
    TIME = "time"
    BINARY = "binary"
    DECIMAL = "decimal"
    JSON = "json"
    ARRAY = "array"
    UNKNOWN = "unknown"

class ConstraintType(str, Enum):
    """Types of database constraints."""
    PRIMARY_KEY = "primary_key"
    FOREIGN_KEY = "foreign_key"
    UNIQUE = "unique"
    CHECK = "check"
    NOT_NULL = "not_null"
    DEFAULT = "default"
    INDEX = "index"

class RelationshipType(str, Enum):
    """Types of relationships between tables."""
    ONE_TO_ONE = "one_to_one"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_ONE = "many_to_one"
    MANY_TO_MANY = "many_to_many"

class ColumnInfo(BaseModel):
    """Information about a database column."""
    name: str = Field(..., description="Name of the column")
    type: ColumnType = Field(..., description="Data type of the column")
    nullable: bool = Field(True, description="Whether the column can be NULL")
    default: Optional[Any] = Field(None, description="Default value for the column")
    max_length: Optional[int] = Field(None, description="Maximum length for string types")
    precision: Optional[int] = Field(None, description="Precision for numeric types")
    scale: Optional[int] = Field(None, description="Scale for numeric types")
    is_primary_key: bool = Field(False, description="Whether the column is part of the primary key")
    is_foreign_key: bool = Field(False, description="Whether the column is a foreign key")
    is_unique: bool = Field(False, description="Whether the column has a unique constraint")
    is_indexed: bool = Field(False, description="Whether the column is indexed")
    description: Optional[str] = Field(None, description="Description or comment for the column")
    foreign_key: Optional[Dict[str, str]] = Field(
        None,
        description="Foreign key reference (table and column)"
    )
    constraints: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Additional constraints on the column"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the column"
    )

class ConstraintInfo(BaseModel):
    """Information about a database constraint."""
    name: str = Field(..., description="Name of the constraint")
    type: ConstraintType = Field(..., description="Type of constraint")
    columns: List[str] = Field(..., description="Columns involved in the constraint")
    table: str = Field(..., description="Table the constraint applies to")
    definition: Optional[str] = Field(None, description="Constraint definition SQL")
    reference_table: Optional[str] = Field(
        None,
        description="Referenced table (for foreign keys)"
    )
    reference_columns: Optional[List[str]] = Field(
        None,
        description="Referenced columns (for foreign keys)"
    )
    is_deferrable: bool = Field(False, description="Whether the constraint is deferrable")
    initially_deferred: bool = Field(
        False,
        description="Whether the constraint is initially deferred"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the constraint"
    )

class IndexInfo(BaseModel):
    """Information about a database index."""
    name: str = Field(..., description="Name of the index")
    table: str = Field(..., description="Name of the table")
    columns: List[str] = Field(..., description="Columns in the index")
    is_unique: bool = Field(False, description="Whether the index enforces uniqueness")
    is_primary: bool = Field(False, description="Whether this is a primary key index")
    is_clustered: bool = Field(False, description="Whether the index is clustered")
    method: Optional[str] = Field(
        None,
        description="Index method/type (e.g., btree, hash, etc.)"
    )
    definition: Optional[str] = Field(None, description="Index definition SQL")
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the index"
    )

class RelationshipInfo(BaseModel):
    """Information about a relationship between tables."""
    name: str = Field(..., description="Name of the relationship")
    type: RelationshipType = Field(..., description="Type of relationship")
    source_table: str = Field(..., description="Source table name")
    source_columns: List[str] = Field(..., description="Source column names")
    target_table: str = Field(..., description="Target table name")
    target_columns: List[str] = Field(..., description="Target column names")
    is_identifying: bool = Field(
        True,
        description="Whether this is an identifying relationship"
    )
    is_enforced: bool = Field(
        True,
        description="Whether the relationship is enforced by the database"
    )
    on_delete: Optional[str] = Field(
        None,
        description="ON DELETE action (e.g., CASCADE, SET NULL)"
    )
    on_update: Optional[str] = Field(
        None,
        description="ON UPDATE action (e.g., CASCADE, SET NULL)"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the relationship"
    )

class TableInfo(BaseModel):
    """Information about a database table."""
    name: str = Field(..., description="Name of the table")
    schema_name: str = Field("public", description="Name of the schema")
    columns: List[ColumnInfo] = Field(
        default_factory=list,
        description="Columns in the table"
    )
    primary_key: List[str] = Field(
        default_factory=list,
        description="Names of primary key columns"
    )
    foreign_keys: List[ConstraintInfo] = Field(
        default_factory=list,
        description="Foreign key constraints"
    )
    indexes: List[IndexInfo] = Field(
        default_factory=list,
        description="Indexes on the table"
    )
    row_count: Optional[int] = Field(
        None,
        description="Approximate number of rows in the table"
    )
    description: Optional[str] = Field(
        None,
        description="Description or comment for the table"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the table"
    )
    created_at: Optional[str] = Field(
        None,
        description="When the table was created"
    )
    updated_at: Optional[str] = Field(
        None,
        description="When the table was last updated"
    )

class SchemaInfo(BaseModel):
    """Complete database schema information."""
    tables: List[TableInfo] = Field(
        default_factory=list,
        description="List of tables in the schema"
    )
    relationships: List[RelationshipInfo] = Field(
        default_factory=list,
        description="Relationships between tables"
    )
    enums: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Custom enum types"
    )
    database_name: Optional[str] = Field(
        None,
        description="Name of the database"
    )
    database_version: Optional[str] = Field(
        None,
        description="Version of the database"
    )
    schema_name: Optional[str] = Field(
        "public",
        description="Name of the schema"
    )
    analyzed_at: str = Field(
        ...,
        description="When the schema was analyzed"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the schema"
    )

class SchemaDiff(BaseModel):
    """Differences between two database schemas."""
    added_tables: List[TableInfo] = Field(
        default_factory=list,
        description="Tables that were added"
    )
    removed_tables: List[str] = Field(
        default_factory=list,
        description="Names of tables that were removed"
    )
    modified_tables: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Tables that were modified"
    )
    added_relationships: List[RelationshipInfo] = Field(
        default_factory=list,
        description="Relationships that were added"
    )
    removed_relationships: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Relationships that were removed"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the differences"
    )

class SchemaValidationResult(BaseModel):
    """Result of schema validation."""
    is_valid: bool = Field(..., description="Whether the schema is valid")
    errors: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of validation errors"
    )
    warnings: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of non-blocking warnings"
    )
    suggestions: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Suggested improvements to the schema"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the validation"
    )
