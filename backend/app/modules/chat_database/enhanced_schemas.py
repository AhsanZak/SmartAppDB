"""
Enhanced Schemas for Advanced Database Chat
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class EntityType(str, Enum):
    """Entity type enumeration."""
    TABLE = "table"
    COLUMN = "column"
    RELATIONSHIP = "relationship"


class RelationshipType(str, Enum):
    """Relationship type enumeration."""
    ONE_TO_ONE = "one_to_one"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_MANY = "many_to_many"


class QueryIntent(str, Enum):
    """Query intent enumeration."""
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    ANALYTICS = "ANALYTICS"
    REPORTING = "REPORTING"
    EXPLORATION = "EXPLORATION"


# Schema Management Schemas
class TableInfo(BaseModel):
    """Table information schema."""
    table_name: str = Field(..., description="Table name")
    table_schema: Optional[str] = Field(None, description="Table schema")
    table_type: str = Field(..., description="Table type")
    description: Optional[str] = Field(None, description="AI-generated description")
    purpose: Optional[str] = Field(None, description="Business purpose")
    is_active: bool = Field(True, description="Whether table is active for queries")
    sample_data: Optional[List[Dict[str, Any]]] = Field(None, description="Sample data")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class ColumnInfo(BaseModel):
    """Column information schema."""
    column_name: str = Field(..., description="Column name")
    data_type: str = Field(..., description="Data type")
    is_nullable: bool = Field(True, description="Whether column is nullable")
    column_default: Optional[str] = Field(None, description="Default value")
    character_maximum_length: Optional[int] = Field(None, description="Character maximum length")
    numeric_precision: Optional[int] = Field(None, description="Numeric precision")
    numeric_scale: Optional[int] = Field(None, description="Numeric scale")
    ordinal_position: int = Field(..., description="Column position")
    description: Optional[str] = Field(None, description="AI-generated description")
    business_purpose: Optional[str] = Field(None, description="Business purpose")
    is_active: bool = Field(True, description="Whether column is active for queries")
    is_primary_key: bool = Field(False, description="Whether column is primary key")
    is_foreign_key: bool = Field(False, description="Whether column is foreign key")
    foreign_key_reference: Optional[str] = Field(None, description="Foreign key reference")
    sample_values: Optional[List[Any]] = Field(None, description="Sample values")
    constraints: Optional[Dict[str, Any]] = Field(None, description="Column constraints")


class RelationshipInfo(BaseModel):
    """Relationship information schema."""
    source_table: str = Field(..., description="Source table name")
    source_column: str = Field(..., description="Source column name")
    target_table: str = Field(..., description="Target table name")
    target_column: str = Field(..., description="Target column name")
    relationship_type: RelationshipType = Field(..., description="Relationship type")
    constraint_name: Optional[str] = Field(None, description="Constraint name")
    description: Optional[str] = Field(None, description="AI-generated description")
    is_active: bool = Field(True, description="Whether relationship is active")


class DatabaseSchemaInfo(BaseModel):
    """Complete database schema information."""
    session_id: str = Field(..., description="Session ID")
    database_type: str = Field(..., description="Database type")
    tables: Dict[str, TableInfo] = Field(..., description="Table information")
    relationships: List[RelationshipInfo] = Field(default_factory=list, description="Table relationships")
    introspected_at: datetime = Field(..., description="Introspection timestamp")
    total_tables: int = Field(..., description="Total number of tables")
    active_tables: int = Field(..., description="Number of active tables")
    total_columns: int = Field(..., description="Total number of columns")
    active_columns: int = Field(..., description="Number of active columns")


# Schema Management Request Schemas
class IntrospectDatabaseRequest(BaseModel):
    """Request to introspect database schema."""
    session_id: str = Field(..., description="Database session ID")
    include_sample_data: bool = Field(True, description="Include sample data")
    generate_descriptions: bool = Field(True, description="Generate AI descriptions")
    index_in_vector_db: bool = Field(True, description="Index in vector database")


class UpdateTableStatusRequest(BaseModel):
    """Request to update table status."""
    session_id: str = Field(..., description="Session ID")
    table_name: str = Field(..., description="Table name")
    is_active: bool = Field(..., description="Active status")
    description: Optional[str] = Field(None, description="Custom description")
    purpose: Optional[str] = Field(None, description="Custom purpose")


class UpdateColumnStatusRequest(BaseModel):
    """Request to update column status."""
    session_id: str = Field(..., description="Session ID")
    table_name: str = Field(..., description="Table name")
    column_name: str = Field(..., description="Column name")
    is_active: bool = Field(..., description="Active status")
    description: Optional[str] = Field(None, description="Custom description")
    business_purpose: Optional[str] = Field(None, description="Custom business purpose")


class UpdateTableDescriptionRequest(BaseModel):
    """Request to update table description."""
    session_id: str = Field(..., description="Session ID")
    table_name: str = Field(..., description="Table name")
    description: str = Field(..., description="New description")
    purpose: Optional[str] = Field(None, description="Business purpose")


class UpdateColumnDescriptionRequest(BaseModel):
    """Request to update column description."""
    session_id: str = Field(..., description="Session ID")
    table_name: str = Field(..., description="Table name")
    column_name: str = Field(..., description="Column name")
    description: str = Field(..., description="New description")
    business_purpose: Optional[str] = Field(None, description="Business purpose")


# Enhanced Natural Language Processing Schemas
class EnhancedNaturalLanguageRequest(BaseModel):
    """Enhanced natural language query request."""
    session_id: str = Field(..., description="Database session ID")
    natural_language: str = Field(..., min_length=1, description="Natural language query")
    context: Optional[str] = Field(None, description="Additional context")
    max_rows: Optional[int] = Field(1000, ge=1, le=10000, description="Maximum rows to return")
    include_schema_context: bool = Field(True, description="Include schema context")
    confidence_threshold: Optional[int] = Field(70, ge=0, le=100, description="Confidence threshold")


class SchemaContextResponse(BaseModel):
    """Schema context response."""
    relevant_tables: List[str] = Field(..., description="Relevant table names")
    relevant_columns: List[str] = Field(..., description="Relevant column names")
    relationships: List[RelationshipInfo] = Field(..., description="Relevant relationships")
    context_summary: str = Field(..., description="Context summary")
    confidence_score: int = Field(..., description="Confidence score")


class EnhancedQueryResult(BaseModel):
    """Enhanced query result with schema context."""
    success: bool = Field(..., description="Query execution success")
    data: Optional[List[Dict[str, Any]]] = Field(None, description="Query result data")
    columns: Optional[List[str]] = Field(None, description="Column names")
    row_count: Optional[int] = Field(None, description="Number of rows returned")
    execution_time_ms: Optional[int] = Field(None, description="Query execution time")
    query_type: Optional[str] = Field(None, description="Detected query type")
    sql_query: Optional[str] = Field(None, description="Generated SQL query")
    natural_language_query: Optional[str] = Field(None, description="Original natural language")
    schema_context: Optional[SchemaContextResponse] = Field(None, description="Schema context used")
    confidence_score: Optional[int] = Field(None, description="Confidence score")
    query_intent: Optional[QueryIntent] = Field(None, description="Detected query intent")
    business_context: Optional[str] = Field(None, description="Business context interpretation")
    used_tables: Optional[List[str]] = Field(None, description="Tables used in query")
    used_columns: Optional[List[str]] = Field(None, description="Columns used in query")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    warnings: Optional[List[str]] = Field(None, description="Query warnings")


class NaturalLanguageQueryResponse(BaseModel):
    """Natural language query response."""
    id: str = Field(..., description="Query ID")
    session_id: str = Field(..., description="Session ID")
    natural_language_query: str = Field(..., description="Natural language query")
    generated_sql: Optional[str] = Field(None, description="Generated SQL")
    confidence_score: Optional[int] = Field(None, description="Confidence score")
    query_intent: Optional[QueryIntent] = Field(None, description="Query intent")
    business_context: Optional[str] = Field(None, description="Business context")
    schema_context: Optional[SchemaContextResponse] = Field(None, description="Schema context")
    execution_success: Optional[bool] = Field(None, description="Execution success")
    execution_time_ms: Optional[int] = Field(None, description="Execution time")
    result_count: Optional[int] = Field(None, description="Result count")
    error_message: Optional[str] = Field(None, description="Error message")
    created_at: datetime = Field(..., description="Query timestamp")


# Schema Analytics Schemas
class SchemaAnalytics(BaseModel):
    """Schema analytics response."""
    total_tables: int = Field(..., description="Total tables")
    active_tables: int = Field(..., description="Active tables")
    total_columns: int = Field(..., description="Total columns")
    active_columns: int = Field(..., description="Active columns")
    total_relationships: int = Field(..., description="Total relationships")
    active_relationships: int = Field(..., description="Active relationships")
    most_queried_tables: List[Dict[str, Any]] = Field(..., description="Most queried tables")
    most_queried_columns: List[Dict[str, Any]] = Field(..., description="Most queried columns")
    schema_completeness: float = Field(..., description="Schema completeness percentage")
    description_coverage: float = Field(..., description="Description coverage percentage")


class SchemaSearchRequest(BaseModel):
    """Schema search request."""
    session_id: str = Field(..., description="Session ID")
    query: str = Field(..., description="Search query")
    entity_types: Optional[List[EntityType]] = Field(None, description="Entity types to search")
    limit: Optional[int] = Field(10, ge=1, le=50, description="Search limit")


class SchemaSearchResult(BaseModel):
    """Schema search result."""
    entity_type: EntityType = Field(..., description="Entity type")
    entity_name: str = Field(..., description="Entity name")
    table_name: Optional[str] = Field(None, description="Table name (for columns)")
    content: str = Field(..., description="Content")
    relevance_score: float = Field(..., description="Relevance score")
    metadata: Dict[str, Any] = Field(..., description="Metadata")
