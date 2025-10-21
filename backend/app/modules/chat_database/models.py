"""
Chat Database Models
"""
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, JSON, ForeignKey, Integer, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base


class DatabaseChatSession(Base):
    """Database chat session model."""
    
    __tablename__ = "database_chat_sessions"
    
    id = Column(String(36), primary_key=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    database_type = Column(String(50), nullable=False, default="postgresql")  # postgresql, mysql, sqlite
    connection_config = Column(JSON, nullable=True)  # Encrypted connection details
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="database_chat_sessions")
    queries = relationship("DatabaseQuery", back_populates="session", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<DatabaseChatSession {self.title}>"


class DatabaseQuery(Base):
    """Database query model."""
    
    __tablename__ = "database_queries"
    
    id = Column(String(36), primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("database_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    query_text = Column(Text, nullable=False)
    query_type = Column(String(50), nullable=False)  # SELECT, INSERT, UPDATE, DELETE, etc.
    natural_language_query = Column(Text, nullable=True)  # Original natural language query
    sql_query = Column(Text, nullable=False)  # Generated/executed SQL
    execution_time_ms = Column(Integer, nullable=True)
    rows_affected = Column(Integer, nullable=True)
    success = Column(Boolean, default=True, nullable=False)
    error_message = Column(Text, nullable=True)
    result_data = Column(JSON, nullable=True)  # Query results (limited for large results)
    query_metadata = Column(JSON, nullable=True)  # Additional query metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    session = relationship("DatabaseChatSession", back_populates="queries")
    user = relationship("User", back_populates="database_queries")
    
    def __repr__(self):
        return f"<DatabaseQuery {self.query_type}>"


class DatabaseSchema(Base):
    """Database schema information model."""
    
    __tablename__ = "database_schemas"
    
    id = Column(String(36), primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("database_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    table_name = Column(String(255), nullable=False)
    column_name = Column(String(255), nullable=False)
    data_type = Column(String(100), nullable=False)
    is_nullable = Column(Boolean, default=True, nullable=False)
    is_primary_key = Column(Boolean, default=False, nullable=False)
    is_foreign_key = Column(Boolean, default=False, nullable=False)
    foreign_key_reference = Column(String(255), nullable=True)
    column_description = Column(Text, nullable=True)
    sample_data = Column(JSON, nullable=True)  # Sample values for the column
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    session = relationship("DatabaseChatSession")
    
    def __repr__(self):
        return f"<DatabaseSchema {self.table_name}.{self.column_name}>"
