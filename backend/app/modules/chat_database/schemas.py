"""
Chat Database Schemas
"""
from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, validator
from enum import Enum


class QueryType(str, Enum):
    """Query type enumeration."""
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    CREATE = "CREATE"
    DROP = "DROP"
    ALTER = "ALTER"
    EXPLAIN = "EXPLAIN"
    DESCRIBE = "DESCRIBE"
    SHOW = "SHOW"


class DatabaseType(str, Enum):
    """Database type enumeration."""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    SQLSERVER = "sqlserver"
    ORACLE = "oracle"


# Request Schemas
class DatabaseConnectionConfig(BaseModel):
    """Database connection configuration."""
    host: str = Field(..., description="Database host")
    port: int = Field(..., description="Database port")
    database: str = Field(..., description="Database name")
    username: str = Field(..., description="Database username")
    password: str = Field(..., description="Database password")
    ssl_mode: Optional[str] = Field("prefer", description="SSL mode")
    connection_timeout: Optional[int] = Field(30, description="Connection timeout in seconds")


class CreateDatabaseSessionRequest(BaseModel):
    """Create database chat session request."""
    title: str = Field(..., min_length=1, max_length=255, description="Session title")
    description: Optional[str] = Field(None, description="Session description")
    database_type: DatabaseType = Field(DatabaseType.POSTGRESQL, description="Database type")
    connection_config: DatabaseConnectionConfig = Field(..., description="Database connection config")


class UpdateDatabaseSessionRequest(BaseModel):
    """Update database chat session request."""
    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Session title")
    description: Optional[str] = Field(None, description="Session description")
    is_active: Optional[bool] = Field(None, description="Session active status")


class ExecuteQueryRequest(BaseModel):
    """Execute database query request."""
    session_id: str = Field(..., description="Database session ID")
    query: str = Field(..., min_length=1, description="SQL query or natural language query")
    query_type: Optional[QueryType] = Field(None, description="Query type (auto-detected if not provided)")
    max_rows: Optional[int] = Field(1000, ge=1, le=10000, description="Maximum rows to return")
    explain_only: Optional[bool] = Field(False, description="Only explain the query without executing")
    safe_mode: Optional[bool] = Field(True, description="Enable safe mode (prevent destructive operations)")


class NaturalLanguageQueryRequest(BaseModel):
    """Natural language to SQL conversion request."""
    session_id: str = Field(..., description="Database session ID")
    natural_language: str = Field(..., min_length=1, description="Natural language query")
    context: Optional[str] = Field(None, description="Additional context for the query")
    max_rows: Optional[int] = Field(1000, ge=1, le=10000, description="Maximum rows to return")


class GetSchemaRequest(BaseModel):
    """Get database schema request."""
    session_id: str = Field(..., description="Database session ID")
    table_name: Optional[str] = Field(None, description="Specific table name (optional)")


# Response Schemas
class QueryResult(BaseModel):
    """Query execution result."""
    success: bool = Field(..., description="Query execution success")
    data: Optional[List[Dict[str, Any]]] = Field(None, description="Query result data")
    columns: Optional[List[str]] = Field(None, description="Column names")
    row_count: Optional[int] = Field(None, description="Number of rows returned")
    execution_time_ms: Optional[int] = Field(None, description="Query execution time in milliseconds")
    query_type: Optional[QueryType] = Field(None, description="Detected query type")
    sql_query: Optional[str] = Field(None, description="Generated SQL query")
    natural_language_summary: Optional[str] = Field(None, description="Natural language interpretation of results")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    warnings: Optional[List[str]] = Field(None, description="Query warnings")


class DatabaseSessionResponse(BaseModel):
    """Database session response."""
    id: str = Field(..., description="Session ID")
    title: str = Field(..., description="Session title")
    description: Optional[str] = Field(None, description="Session description")
    database_type: DatabaseType = Field(..., description="Database type")
    is_active: bool = Field(..., description="Session active status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    query_count: Optional[int] = Field(None, description="Number of queries in this session")


class DatabaseSchemaResponse(BaseModel):
    """Database schema response."""
    table_name: str = Field(..., description="Table name")
    columns: List[Dict[str, Any]] = Field(..., description="Table columns information")
    sample_data: Optional[Dict[str, List[Any]]] = Field(None, description="Sample data for each column")
    relationships: Optional[List[Dict[str, Any]]] = Field(None, description="Table relationships")


class DatabaseQueryResponse(BaseModel):
    """Database query response."""
    id: str = Field(..., description="Query ID")
    session_id: str = Field(..., description="Session ID")
    query_text: str = Field(..., description="Original query text")
    query_type: QueryType = Field(..., description="Query type")
    natural_language_query: Optional[str] = Field(None, description="Natural language query")
    sql_query: str = Field(..., description="Executed SQL query")
    execution_time_ms: Optional[int] = Field(None, description="Execution time")
    rows_affected: Optional[int] = Field(None, description="Rows affected")
    success: bool = Field(..., description="Query success")
    error_message: Optional[str] = Field(None, description="Error message")
    result_data: Optional[List[Dict[str, Any]]] = Field(None, description="Query results")
    created_at: datetime = Field(..., description="Query timestamp")


class DatabaseStatsResponse(BaseModel):
    """Database statistics response."""
    total_sessions: int = Field(..., description="Total number of sessions")
    active_sessions: int = Field(..., description="Number of active sessions")
    total_queries: int = Field(..., description="Total number of queries")
    successful_queries: int = Field(..., description="Number of successful queries")
    failed_queries: int = Field(..., description="Number of failed queries")
    avg_execution_time_ms: Optional[float] = Field(None, description="Average execution time")
    most_used_tables: List[Dict[str, Any]] = Field(..., description="Most frequently queried tables")
    query_types_distribution: Dict[str, int] = Field(..., description="Distribution of query types")


# Update User model relationships
class UserDatabaseSessions(BaseModel):
    """User database sessions relationship."""
    database_chat_sessions: List[DatabaseSessionResponse] = Field(default_factory=list)


class UserDatabaseQueries(BaseModel):
    """User database queries relationship."""
    database_queries: List[DatabaseQueryResponse] = Field(default_factory=list)
