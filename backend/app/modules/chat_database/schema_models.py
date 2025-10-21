"""
Enhanced Schema Models for Database Chat
"""
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, JSON, ForeignKey, Integer, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base


class DatabaseTable(Base):
    """Database table information model."""
    
    __tablename__ = "database_tables"
    
    id = Column(String(36), primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("database_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    table_name = Column(String(255), nullable=False)
    table_schema = Column(String(255), nullable=True)
    table_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)  # AI-generated description
    purpose = Column(Text, nullable=True)  # Business purpose
    is_active = Column(Boolean, default=True, nullable=False)
    sample_data = Column(JSON, nullable=True)  # Sample data for context
    metadata = Column(JSON, nullable=True)  # Additional table metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    session = relationship("DatabaseChatSession")
    columns = relationship("DatabaseTableColumn", back_populates="table", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<DatabaseTable {self.table_name}>"


class DatabaseTableColumn(Base):
    """Database table column information model."""
    
    __tablename__ = "database_table_columns"
    
    id = Column(String(36), primary_key=True, index=True)
    table_id = Column(String(36), ForeignKey("database_tables.id", ondelete="CASCADE"), nullable=False)
    session_id = Column(String(36), ForeignKey("database_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    column_name = Column(String(255), nullable=False)
    data_type = Column(String(100), nullable=False)
    is_nullable = Column(Boolean, default=True, nullable=False)
    column_default = Column(Text, nullable=True)
    character_maximum_length = Column(Integer, nullable=True)
    numeric_precision = Column(Integer, nullable=True)
    numeric_scale = Column(Integer, nullable=True)
    ordinal_position = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)  # AI-generated description
    business_purpose = Column(Text, nullable=True)  # Business purpose
    is_active = Column(Boolean, default=True, nullable=False)
    is_primary_key = Column(Boolean, default=False, nullable=False)
    is_foreign_key = Column(Boolean, default=False, nullable=False)
    foreign_key_reference = Column(String(255), nullable=True)
    sample_values = Column(JSON, nullable=True)  # Sample values for context
    constraints = Column(JSON, nullable=True)  # Column constraints
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    table = relationship("DatabaseTable", back_populates="columns")
    session = relationship("DatabaseChatSession")
    
    def __repr__(self):
        return f"<DatabaseTableColumn {self.column_name}>"


class DatabaseRelationship(Base):
    """Database relationship information model."""
    
    __tablename__ = "database_relationships"
    
    id = Column(String(36), primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("database_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    source_table = Column(String(255), nullable=False)
    source_column = Column(String(255), nullable=False)
    target_table = Column(String(255), nullable=False)
    target_column = Column(String(255), nullable=False)
    relationship_type = Column(String(50), nullable=False)  # one_to_one, one_to_many, many_to_many
    constraint_name = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)  # AI-generated description
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    session = relationship("DatabaseChatSession")
    
    def __repr__(self):
        return f"<DatabaseRelationship {self.source_table}.{self.source_column} -> {self.target_table}.{self.target_column}>"


class SchemaVectorIndex(Base):
    """Schema vector index for context-aware queries."""
    
    __tablename__ = "schema_vector_index"
    
    id = Column(String(36), primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("database_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    entity_type = Column(String(50), nullable=False)  # table, column, relationship
    entity_id = Column(String(36), nullable=False)  # ID of the entity
    entity_name = Column(String(255), nullable=False)  # Name of the entity
    content = Column(Text, nullable=False)  # Content to be vectorized
    vector_id = Column(String(255), nullable=True)  # Vector database ID
    embedding_model = Column(String(100), nullable=True)  # Embedding model used
    is_indexed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    session = relationship("DatabaseChatSession")
    
    def __repr__(self):
        return f"<SchemaVectorIndex {self.entity_type}:{self.entity_name}>"


class NaturalLanguageQuery(Base):
    """Enhanced natural language query model with schema context."""
    
    __tablename__ = "natural_language_queries"
    
    id = Column(String(36), primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("database_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    natural_language_query = Column(Text, nullable=False)
    schema_context = Column(Text, nullable=True)  # Relevant schema context used
    generated_sql = Column(Text, nullable=True)  # Generated SQL query
    confidence_score = Column(Integer, nullable=True)  # Confidence score (0-100)
    used_tables = Column(JSON, nullable=True)  # Tables used in the query
    used_columns = Column(JSON, nullable=True)  # Columns used in the query
    query_intent = Column(String(100), nullable=True)  # Detected intent (SELECT, INSERT, etc.)
    business_context = Column(Text, nullable=True)  # Business context interpretation
    execution_success = Column(Boolean, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    result_count = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    session = relationship("DatabaseChatSession")
    user = relationship("User")
    
    def __repr__(self):
        return f"<NaturalLanguageQuery {self.natural_language_query[:50]}...>"
