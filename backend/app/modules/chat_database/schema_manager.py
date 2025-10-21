"""
Advanced Schema Management System
Handles database schema introspection, AI descriptions, and vector integration
"""
import asyncio
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text, create_engine, MetaData, Table, Column, String, Integer, Boolean, Text, JSON, ForeignKey
from sqlalchemy.exc import SQLAlchemyError
import pandas as pd
from app.core.database import SessionLocal
from app.core.logger import logger
from app.modules.chat_database.models import DatabaseChatSession, DatabaseSchema
from app.modules.chat_database.schemas import DatabaseSchemaResponse
from app.modules.knowledge_bases.rag_service import RAGService


class SchemaIntrospector:
    """Handles database schema introspection and analysis."""
    
    def __init__(self, connection):
        self.connection = connection
        self.db_type = None
    
    def detect_database_type(self) -> str:
        """Detect the database type from connection."""
        try:
            with self.connection.connect() as conn:
                # Try PostgreSQL
                try:
                    conn.execute(text("SELECT version()"))
                    return "postgresql"
                except:
                    pass
                
                # Try MySQL
                try:
                    conn.execute(text("SELECT VERSION()"))
                    return "mysql"
                except:
                    pass
                
                # Try SQLite
                try:
                    conn.execute(text("SELECT sqlite_version()"))
                    return "sqlite"
                except:
                    pass
                
                return "unknown"
        except Exception as e:
            logger.error(f"Failed to detect database type: {e}")
            return "unknown"
    
    def get_tables(self) -> List[Dict[str, Any]]:
        """Get all tables from the database."""
        try:
            with self.connection.connect() as conn:
                if self.db_type == "postgresql":
                    query = """
                    SELECT 
                        table_name,
                        table_schema,
                        table_type
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name
                    """
                elif self.db_type == "mysql":
                    query = """
                    SELECT 
                        table_name,
                        table_schema,
                        table_type
                    FROM information_schema.tables 
                    WHERE table_schema = DATABASE()
                    ORDER BY table_name
                    """
                else:
                    # Generic approach
                    query = """
                    SELECT 
                        table_name,
                        'default' as table_schema,
                        'BASE TABLE' as table_type
                    FROM information_schema.tables 
                    ORDER BY table_name
                    """
                
                result = conn.execute(text(query))
                tables = []
                for row in result:
                    tables.append({
                        'table_name': row[0],
                        'table_schema': row[1],
                        'table_type': row[2]
                    })
                
                return tables
                
        except Exception as e:
            logger.error(f"Failed to get tables: {e}")
            return []
    
    def get_table_columns(self, table_name: str) -> List[Dict[str, Any]]:
        """Get columns for a specific table."""
        try:
            with self.connection.connect() as conn:
                if self.db_type == "postgresql":
                    query = """
                    SELECT 
                        column_name,
                        data_type,
                        is_nullable,
                        column_default,
                        character_maximum_length,
                        numeric_precision,
                        numeric_scale,
                        ordinal_position
                    FROM information_schema.columns 
                    WHERE table_name = :table_name
                    AND table_schema = 'public'
                    ORDER BY ordinal_position
                    """
                elif self.db_type == "mysql":
                    query = """
                    SELECT 
                        column_name,
                        data_type,
                        is_nullable,
                        column_default,
                        character_maximum_length,
                        numeric_precision,
                        numeric_scale,
                        ordinal_position
                    FROM information_schema.columns 
                    WHERE table_name = :table_name
                    AND table_schema = DATABASE()
                    ORDER BY ordinal_position
                    """
                else:
                    query = """
                    SELECT 
                        column_name,
                        data_type,
                        is_nullable,
                        column_default,
                        character_maximum_length,
                        numeric_precision,
                        numeric_scale,
                        ordinal_position
                    FROM information_schema.columns 
                    WHERE table_name = :table_name
                    ORDER BY ordinal_position
                    """
                
                result = conn.execute(text(query), {"table_name": table_name})
                columns = []
                for row in result:
                    columns.append({
                        'column_name': row[0],
                        'data_type': row[1],
                        'is_nullable': row[2] == 'YES',
                        'column_default': row[3],
                        'character_maximum_length': row[4],
                        'numeric_precision': row[5],
                        'numeric_scale': row[6],
                        'ordinal_position': row[7]
                    })
                
                return columns
                
        except Exception as e:
            logger.error(f"Failed to get columns for table {table_name}: {e}")
            return []
    
    def get_foreign_keys(self, table_name: str) -> List[Dict[str, Any]]:
        """Get foreign key relationships for a table."""
        try:
            with self.connection.connect() as conn:
                if self.db_type == "postgresql":
                    query = """
                    SELECT 
                        kcu.column_name,
                        ccu.table_name AS foreign_table_name,
                        ccu.column_name AS foreign_column_name,
                        tc.constraint_name
                    FROM information_schema.table_constraints AS tc 
                    JOIN information_schema.key_column_usage AS kcu
                        ON tc.constraint_name = kcu.constraint_name
                        AND tc.table_schema = kcu.table_schema
                    JOIN information_schema.constraint_column_usage AS ccu
                        ON ccu.constraint_name = tc.constraint_name
                        AND ccu.table_schema = tc.table_schema
                    WHERE tc.constraint_type = 'FOREIGN KEY' 
                    AND tc.table_name = :table_name
                    """
                elif self.db_type == "mysql":
                    query = """
                    SELECT 
                        column_name,
                        referenced_table_name,
                        referenced_column_name,
                        constraint_name
                    FROM information_schema.key_column_usage
                    WHERE table_name = :table_name
                    AND referenced_table_name IS NOT NULL
                    """
                else:
                    return []
                
                result = conn.execute(text(query), {"table_name": table_name})
                foreign_keys = []
                for row in result:
                    foreign_keys.append({
                        'column_name': row[0],
                        'referenced_table': row[1],
                        'referenced_column': row[2],
                        'constraint_name': row[3]
                    })
                
                return foreign_keys
                
        except Exception as e:
            logger.error(f"Failed to get foreign keys for table {table_name}: {e}")
            return []
    
    def get_sample_data(self, table_name: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get sample data from a table."""
        try:
            with self.connection.connect() as conn:
                query = f"SELECT * FROM {table_name} LIMIT {limit}"
                result = conn.execute(text(query))
                
                sample_data = []
                for row in result:
                    sample_data.append(dict(row._mapping))
                
                return sample_data
                
        except Exception as e:
            logger.error(f"Failed to get sample data for table {table_name}: {e}")
            return []


class AISchemaDescriber:
    """Generates AI-based descriptions for database schema elements."""
    
    def __init__(self, rag_service: RAGService):
        self.rag_service = rag_service
    
    async def describe_table(self, table_info: Dict[str, Any], columns: List[Dict[str, Any]], 
                           sample_data: List[Dict[str, Any]] = None) -> str:
        """Generate AI description for a table."""
        try:
            # Prepare context
            context = {
                "table_name": table_info.get("table_name"),
                "table_type": table_info.get("table_type"),
                "columns": columns,
                "sample_data": sample_data[:3] if sample_data else []  # Limit sample data
            }
            
            # Create prompt for table description
            prompt = f"""
            Analyze this database table and provide a comprehensive description:
            
            Table: {context['table_name']}
            Type: {context['table_type']}
            
            Columns:
            {json.dumps(columns, indent=2)}
            
            Sample Data:
            {json.dumps(context['sample_data'], indent=2)}
            
            Please provide:
            1. A clear description of what this table represents
            2. The purpose of each column
            3. Relationships and business logic
            4. Common use cases and queries
            5. Data patterns and constraints
            
            Make the description natural and helpful for understanding the table's purpose.
            """
            
            # Use RAG service to generate description
            response = await self.rag_service.generate_answer(
                query=prompt,
                language="en"
            )
            
            return response.get("answer", "No description available")
            
        except Exception as e:
            logger.error(f"Failed to generate table description: {e}")
            return f"Table {table_info.get('table_name', 'unknown')} - Description generation failed"
    
    async def describe_column(self, column_info: Dict[str, Any], table_context: Dict[str, Any]) -> str:
        """Generate AI description for a column."""
        try:
            prompt = f"""
            Analyze this database column and provide a clear description:
            
            Column: {column_info.get('column_name')}
            Data Type: {column_info.get('data_type')}
            Nullable: {column_info.get('is_nullable')}
            Default: {column_info.get('column_default')}
            
            Table Context:
            {json.dumps(table_context, indent=2)}
            
            Please provide:
            1. What this column represents
            2. The data it contains
            3. Business purpose and usage
            4. Constraints and rules
            5. Example values and patterns
            
            Make it clear and concise.
            """
            
            response = await self.rag_service.generate_answer(
                query=prompt,
                language="en"
            )
            
            return response.get("answer", "No description available")
            
        except Exception as e:
            logger.error(f"Failed to generate column description: {e}")
            return f"Column {column_info.get('column_name', 'unknown')} - Description generation failed"


class VectorSchemaManager:
    """Manages schema information in vector database for context-aware queries."""
    
    def __init__(self, rag_service: RAGService):
        self.rag_service = rag_service
    
    async def index_schema(self, session_id: str, schema_data: Dict[str, Any]) -> bool:
        """Index schema information in vector database."""
        try:
            # For now, just log the schema data
            # In a full implementation, this would index the schema in the vector database
            logger.info(f"Schema indexed for session {session_id}: {len(schema_data.get('tables', {}))} tables")
            
            # Prepare schema documents
            documents = []
            
            # Add table descriptions
            for table_name, table_info in schema_data.get("tables", {}).items():
                doc_content = f"""
                Table: {table_name}
                Description: {table_info.get('description', 'No description')}
                Columns: {', '.join([col['column_name'] for col in table_info.get('columns', [])])}
                Purpose: {table_info.get('purpose', 'Not specified')}
                """
                
                documents.append({
                    "content": doc_content,
                    "metadata": {
                        "type": "table",
                        "table_name": table_name,
                        "session_id": session_id
                    }
                })
                
                # Add column descriptions
                for column in table_info.get("columns", []):
                    col_doc = f"""
                    Column: {column['column_name']} in table {table_name}
                    Type: {column['data_type']}
                    Description: {column.get('description', 'No description')}
                    Nullable: {column.get('is_nullable', False)}
                    """
                    
                    documents.append({
                        "content": col_doc,
                        "metadata": {
                            "type": "column",
                            "table_name": table_name,
                            "column_name": column['column_name'],
                            "session_id": session_id
                        }
                    })
            
            # Store in memory for now (in production, use vector database)
            self._schema_cache = self._schema_cache or {}
            self._schema_cache[session_id] = documents
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to index schema: {e}")
            return False
    
    async def get_schema_context(self, session_id: str, query: str) -> str:
        """Get relevant schema context for a query."""
        try:
            # For now, return a simple context based on cached data
            if hasattr(self, '_schema_cache') and session_id in self._schema_cache:
                documents = self._schema_cache[session_id]
                # Simple keyword matching for now
                relevant_docs = []
                query_lower = query.lower()
                
                for doc in documents:
                    if any(keyword in doc["content"].lower() for keyword in query_lower.split()):
                        relevant_docs.append(doc)
                
                if relevant_docs:
                    context = "\n".join([doc["content"] for doc in relevant_docs[:5]])
                    return context
            
            return "No relevant schema context found"
                
        except Exception as e:
            logger.error(f"Failed to get schema context: {e}")
            return ""


class AdvancedSchemaManager:
    """Main schema management system."""
    
    def __init__(self, rag_service: RAGService):
        self.rag_service = rag_service
        self.introspector = None
        self.ai_describer = AISchemaDescriber(rag_service)
        self.vector_manager = VectorSchemaManager(rag_service)
    
    def introspect_database_sync(self, connection, session_id: str) -> Dict[str, Any]:
        """Perform comprehensive database introspection (synchronous version)."""
        try:
            self.introspector = SchemaIntrospector(connection)
            self.introspector.db_type = self.introspector.detect_database_type()
            
            # Get all tables
            tables = self.introspector.get_tables()
            
            schema_data = {
                "session_id": session_id,
                "database_type": self.introspector.db_type,
                "tables": [],
                "introspected_at": datetime.utcnow().isoformat()
            }
            
            # Process each table
            for table in tables:
                table_name = table["table_name"]
                
                # Get columns
                columns = self.introspector.get_table_columns(table_name)
                
                # Get relationships (foreign keys)
                relationships = self.introspector.get_foreign_keys(table_name)
                
                # Get sample data
                sample_data = self.introspector.get_sample_data(table_name, limit=5)
                
                # Create table info
                table_info = {
                    "table_name": table_name,
                    "table_type": table.get("table_type", "BASE TABLE"),
                    "table_comment": table.get("table_comment", ""),
                    "columns": columns,
                    "relationships": relationships,
                    "sample_data": sample_data,
                    "is_active": True,
                    "description": f"Table {table_name}",
                    "purpose": "Database table"
                }
                
                schema_data["tables"].append(table_info)
            
            return schema_data
            
        except Exception as e:
            logger.error(f"Database introspection failed: {e}")
            return {
                "session_id": session_id,
                "database_type": "unknown",
                "tables": [],
                "error": str(e),
                "introspected_at": datetime.utcnow().isoformat()
            }

    async def introspect_database(self, session_id: str, connection) -> Dict[str, Any]:
        """Perform comprehensive database introspection."""
        try:
            self.introspector = SchemaIntrospector(connection)
            self.introspector.db_type = self.introspector.detect_database_type()
            
            # Get all tables
            tables = self.introspector.get_tables()
            
            schema_data = {
                "session_id": session_id,
                "database_type": self.introspector.db_type,
                "tables": {},
                "introspected_at": datetime.utcnow().isoformat()
            }
            
            # Process each table
            for table in tables:
                table_name = table["table_name"]
                
                # Get columns
                columns = self.introspector.get_table_columns(table_name)
                
                # Get foreign keys
                foreign_keys = self.introspector.get_foreign_keys(table_name)
                
                # Get sample data
                sample_data = self.introspector.get_sample_data(table_name)
                
                # Generate AI descriptions
                table_context = {
                    "table_info": table,
                    "columns": columns,
                    "foreign_keys": foreign_keys,
                    "sample_data": sample_data
                }
                
                table_description = await self.ai_describer.describe_table(
                    table, columns, sample_data
                )
                
                # Generate column descriptions
                column_descriptions = {}
                for column in columns:
                    col_description = await self.ai_describer.describe_column(
                        column, table_context
                    )
                    column_descriptions[column["column_name"]] = col_description
                
                # Store table information
                schema_data["tables"][table_name] = {
                    "table_info": table,
                    "columns": columns,
                    "foreign_keys": foreign_keys,
                    "sample_data": sample_data,
                    "description": table_description,
                    "column_descriptions": column_descriptions,
                    "is_active": True,  # Default to active
                    "active_columns": [col["column_name"] for col in columns]  # All columns active by default
                }
            
            # Index schema in vector database
            await self.vector_manager.index_schema(session_id, schema_data)
            
            return schema_data
            
        except Exception as e:
            logger.error(f"Failed to introspect database: {e}")
            return {}
    
    async def update_table_status(self, session_id: str, table_name: str, is_active: bool) -> bool:
        """Update table activation status."""
        try:
            # This would update the database record
            # For now, we'll just log the change
            logger.info(f"Table {table_name} in session {session_id} set to {'active' if is_active else 'inactive'}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update table status: {e}")
            return False
    
    async def update_column_status(self, session_id: str, table_name: str, column_name: str, is_active: bool) -> bool:
        """Update column activation status."""
        try:
            # This would update the database record
            logger.info(f"Column {column_name} in table {table_name} in session {session_id} set to {'active' if is_active else 'inactive'}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update column status: {e}")
            return False
    
    async def get_schema_context_for_query(self, session_id: str, natural_language_query: str) -> str:
        """Get relevant schema context for natural language query."""
        try:
            context = await self.vector_manager.get_schema_context(session_id, natural_language_query)
            return context
            
        except Exception as e:
            logger.error(f"Failed to get schema context: {e}")
            return ""
