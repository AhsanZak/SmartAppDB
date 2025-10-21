"""
Chat Database Service
"""
import asyncio
import json
import re
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text, create_engine, MetaData, Table, Column, String, Integer
from sqlalchemy.exc import SQLAlchemyError
import pandas as pd
from cryptography.fernet import Fernet
import base64
import hashlib

from app.core.database import SessionLocal
from app.core.logger import logger
from app.modules.chat_database.models import DatabaseChatSession, DatabaseQuery, DatabaseSchema
from app.modules.chat_database.schemas import (
    QueryType, DatabaseType, QueryResult, DatabaseSessionResponse,
    DatabaseSchemaResponse, DatabaseQueryResponse, DatabaseStatsResponse
)


class DatabaseConnectionManager:
    """Manages database connections securely."""
    
    def __init__(self):
        self._connections: Dict[str, Any] = {}
        self._encryption_key = self._get_or_create_encryption_key()
        self._cipher = Fernet(self._encryption_key)
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key for connection configs."""
        # In production, this should be stored securely
        # Use a proper Fernet key - this is a pre-generated key for development
        import base64
        # This is a proper 32-byte key encoded as URL-safe base64
        key_string = "your-32-byte-key-here-change-in-production-12345678901234567890123456789012"
        return base64.urlsafe_b64encode(key_string.encode()[:32])
    
    def _encrypt_config(self, config: Dict[str, Any]) -> str:
        """Encrypt connection configuration."""
        config_json = json.dumps(config)
        encrypted = self._cipher.encrypt(config_json.encode())
        return base64.b64encode(encrypted).decode()
    
    def _decrypt_config(self, encrypted_config: str) -> Dict[str, Any]:
        """Decrypt connection configuration."""
        encrypted = base64.b64decode(encrypted_config.encode())
        decrypted = self._cipher.decrypt(encrypted)
        return json.loads(decrypted.decode())
    
    def create_connection(self, session_id: str, config: Dict[str, Any]) -> str:
        """Create and store database connection."""
        try:
            # Debug: Log the configuration structure
            logger.info(f"Creating connection for session {session_id} with config keys: {list(config.keys())}")
            
            # Validate required fields
            required_fields = ['host', 'port', 'database', 'username', 'password']
            for field in required_fields:
                if field not in config:
                    raise ValueError(f"Missing required field: {field}")
            
            # Encrypt the configuration
            encrypted_config = self._encrypt_config(config)
            
            # Create connection string
            db_type = config.get('database_type', 'postgresql')
            if db_type == 'postgresql':
                conn_str = f"postgresql://{config['username']}:{config['password']}@{config['host']}:{config['port']}/{config['database']}"
            elif db_type == 'mysql':
                conn_str = f"mysql+pymysql://{config['username']}:{config['password']}@{config['host']}:{config['port']}/{config['database']}"
            else:
                raise ValueError(f"Unsupported database type: {db_type}")
            
            logger.info(f"Testing connection string: {conn_str.replace(config['password'], '***')}")
            
            # Test connection
            engine = create_engine(conn_str, echo=False)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            # Store connection
            self._connections[session_id] = {
                'engine': engine,
                'encrypted_config': encrypted_config,
                'created_at': datetime.utcnow()
            }
            
            logger.info(f"Database connection created for session {session_id}")
            return encrypted_config
            
        except Exception as e:
            logger.error(f"Failed to create database connection: {e}")
            raise
    
    def get_connection(self, session_id: str):
        """Get database connection for session."""
        if session_id not in self._connections:
            # Try to recreate connection from session data
            logger.warning(f"Connection not found for session {session_id}, attempting to recreate...")
            try:
                # Get session from database
                db = SessionLocal()
                session = db.query(DatabaseChatSession).filter(DatabaseChatSession.id == session_id).first()
                if session:
                    # Decrypt the connection configuration
                    if 'encrypted' in session.connection_config:
                        decrypted_config = self._decrypt_config(session.connection_config['encrypted'])
                        # Recreate connection with decrypted config
                        self.create_connection(session_id, decrypted_config)
                    else:
                        # Use the connection config directly if not encrypted
                        self.create_connection(session_id, session.connection_config)
                    db.close()
                else:
                    raise ValueError(f"Session {session_id} not found in database")
            except Exception as e:
                logger.error(f"Failed to recreate connection: {e}")
                raise ValueError(f"No connection found for session {session_id}")
        
        return self._connections[session_id]['engine']
    
    def close_connection(self, session_id: str):
        """Close database connection."""
        if session_id in self._connections:
            try:
                self._connections[session_id]['engine'].dispose()
                del self._connections[session_id]
                logger.info(f"Database connection closed for session {session_id}")
            except Exception as e:
                logger.error(f"Error closing connection: {e}")


class SQLQueryAnalyzer:
    """Analyzes and processes SQL queries."""
    
    @staticmethod
    def detect_query_type(query: str) -> QueryType:
        """Detect SQL query type."""
        query_upper = query.strip().upper()
        
        if query_upper.startswith('SELECT'):
            return QueryType.SELECT
        elif query_upper.startswith('INSERT'):
            return QueryType.INSERT
        elif query_upper.startswith('UPDATE'):
            return QueryType.UPDATE
        elif query_upper.startswith('DELETE'):
            return QueryType.DELETE
        elif query_upper.startswith('CREATE'):
            return QueryType.CREATE
        elif query_upper.startswith('DROP'):
            return QueryType.DROP
        elif query_upper.startswith('ALTER'):
            return QueryType.ALTER
        elif query_upper.startswith('EXPLAIN'):
            return QueryType.EXPLAIN
        elif query_upper.startswith('DESCRIBE') or query_upper.startswith('DESC'):
            return QueryType.DESCRIBE
        elif query_upper.startswith('SHOW'):
            return QueryType.SHOW
        else:
            return QueryType.SELECT  # Default
    
    @staticmethod
    def is_destructive_query(query: str) -> bool:
        """Check if query is potentially destructive."""
        destructive_keywords = [
            'DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'UPDATE',
            'INSERT', 'CREATE', 'REPLACE'
        ]
        query_upper = query.upper()
        return any(keyword in query_upper for keyword in destructive_keywords)
    
    @staticmethod
    def validate_query_safety(query: str, safe_mode: bool = True) -> Tuple[bool, str]:
        """Validate query safety."""
        if not safe_mode:
            return True, ""
        
        # Check for dangerous operations
        dangerous_patterns = [
            r'DROP\s+DATABASE',
            r'DROP\s+SCHEMA',
            r'TRUNCATE\s+TABLE',
            r'DELETE\s+FROM\s+\w+\s*;?\s*$',  # DELETE without WHERE
            r'UPDATE\s+\w+\s+SET.*;?\s*$'  # UPDATE without WHERE
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return False, f"Potentially dangerous operation detected: {pattern}"
        
        return True, ""


class NaturalLanguageProcessor:
    """Processes natural language queries into SQL."""
    
    def __init__(self):
        self.common_patterns = {
            r'show me all (.+)': r'SELECT * FROM \1',
            r'list all (.+)': r'SELECT * FROM \1',
            r'count (.+)': r'SELECT COUNT(*) FROM \1',
            r'find (.+) where (.+)': r'SELECT * FROM \1 WHERE \2',
            r'get (.+) from (.+)': r'SELECT \1 FROM \2',
        }
    
    def process_natural_language(self, query: str, schema_info: List[Dict] = None) -> str:
        """Convert natural language to SQL using Ollama."""
        query_lower = query.lower().strip()
        
        # Simple pattern matching for common queries
        for pattern, sql_template in self.common_patterns.items():
            match = re.search(pattern, query_lower)
            if match:
                return sql_template.format(*match.groups())
        
        # Use Ollama for complex natural language to SQL conversion
        return self._convert_with_ollama(query, schema_info)
    
    def _convert_with_ollama(self, query: str, schema_info: List[Dict] = None) -> str:
        """Convert natural language to SQL using Ollama."""
        try:
            from app.shared.ollama_client import ollama_client
            import asyncio
            
            # Prepare schema context
            schema_context = ""
            if schema_info:
                schema_context = self._build_schema_context(schema_info)
            
            # Create prompt for NL2SQL conversion
            prompt = self._create_nl2sql_prompt(query, schema_context)
            
            # Use Ollama to convert natural language to SQL
            messages = [
                {"role": "system", "content": "You are a SQL expert. Convert natural language queries to SQL. Only return the SQL query, no explanations."},
                {"role": "user", "content": prompt}
            ]
            
            # Run the async function in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                response = loop.run_until_complete(
                    ollama_client.generate_chat_response(
                        messages=messages,
                        stream=False,
                        temperature=0.1,
                        max_tokens=500
                    )
                )
                return response.strip()
            finally:
                loop.close()
                
        except Exception as e:
            logger.error(f"Failed to convert natural language to SQL with Ollama: {e}")
            # Fallback to a safe query
            return "SELECT 1 as error_message"
    
    def _build_schema_context(self, schema_info: List[Dict]) -> str:
        """Build schema context for NL2SQL conversion."""
        if not schema_info:
            return ""
        
        context_parts = ["Available tables and columns:"]
        for table in schema_info:
            table_name = table.get('table_name', 'unknown')
            columns = table.get('columns', [])
            context_parts.append(f"\nTable: {table_name}")
            for col in columns:
                col_name = col.get('column_name', 'unknown')
                col_type = col.get('data_type', 'unknown')
                context_parts.append(f"  - {col_name} ({col_type})")
        
        return "\n".join(context_parts)
    
    def _create_nl2sql_prompt(self, query: str, schema_context: str) -> str:
        """Create prompt for NL2SQL conversion."""
        return f"""
Convert this natural language query to SQL:

Query: "{query}"

{schema_context}

Rules:
1. Only return the SQL query, no explanations
2. Use proper SQL syntax
3. If the query is unclear, make reasonable assumptions
4. Use LIMIT to prevent large result sets
5. Use proper table and column names from the schema

SQL Query:
"""
    
    def interpret_query_results(self, original_query: str, sql_query: str, results: List[Dict], schema_info: List[Dict] = None) -> str:
        """Interpret query results and provide natural language summary."""
        try:
            from app.shared.ollama_client import ollama_client
            import asyncio
            
            # Prepare results context
            results_context = self._build_results_context(results)
            schema_context = self._build_schema_context(schema_info) if schema_info else ""
            
            # Create prompt for result interpretation
            prompt = self._create_result_interpretation_prompt(original_query, sql_query, results_context, schema_context)
            
            # Use Ollama to interpret results
            messages = [
                {"role": "system", "content": "You are a data analyst. Interpret query results and provide clear, natural language summaries. Be conversational and helpful."},
                {"role": "user", "content": prompt}
            ]
            
            # Run the async function in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                response = loop.run_until_complete(
                    ollama_client.generate_chat_response(
                        messages=messages,
                        stream=False,
                        temperature=0.3,
                        max_tokens=800
                    )
                )
                return response.strip()
            finally:
                loop.close()
                
        except Exception as e:
            logger.error(f"Failed to interpret query results with Ollama: {e}")
            # Fallback to basic summary
            return f"Query executed successfully. Found {len(results)} results."
    
    def _build_results_context(self, results: List[Dict]) -> str:
        """Build context from query results."""
        if not results:
            return "No results found."
        
        # Limit results for context (first 10 rows)
        limited_results = results[:10]
        
        context_parts = [f"Query returned {len(results)} results. Here are the first {len(limited_results)} rows:"]
        
        for i, row in enumerate(limited_results, 1):
            row_data = []
            for key, value in row.items():
                row_data.append(f"{key}: {value}")
            context_parts.append(f"Row {i}: {', '.join(row_data)}")
        
        if len(results) > 10:
            context_parts.append(f"... and {len(results) - 10} more rows")
        
        return "\n".join(context_parts)
    
    def _create_result_interpretation_prompt(self, original_query: str, sql_query: str, results_context: str, schema_context: str) -> str:
        """Create prompt for result interpretation."""
        return f"""
Based on the following information, provide a natural language summary of the query results:

Original Question: "{original_query}"

SQL Query Executed: {sql_query}

Query Results:
{results_context}

{schema_context}

Please provide:
1. A clear answer to the original question
2. Key insights from the data
3. Any notable patterns or trends
4. Summary statistics if relevant

Be conversational and helpful. If there are no results, explain why and suggest what the user might try instead.
"""


class DatabaseChatService:
    """Main service for database chat functionality."""
    
    def __init__(self):
        self.connection_manager = DatabaseConnectionManager()
        self.query_analyzer = SQLQueryAnalyzer()
        self.nl_processor = NaturalLanguageProcessor()
    
    def _make_json_serializable(self, obj):
        """Convert any object to JSON-serializable format."""
        if obj is None:
            return None
        elif isinstance(obj, (str, int, float, bool)):
            return obj
        elif isinstance(obj, dict):
            return {str(k): self._make_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [self._make_json_serializable(item) for item in obj]
        elif hasattr(obj, 'isoformat'):  # Handle datetime/date objects
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):
            # Convert objects with __dict__ to dictionaries
            return self._make_json_serializable(obj.__dict__)
        else:
            # Convert everything else to string
            return str(obj)
    
    def test_connection(self, database_type: DatabaseType, connection_config: Dict[str, Any]) -> Dict[str, Any]:
        """Test database connection without creating a session."""
        try:
            # Create a temporary connection manager for testing
            temp_manager = DatabaseConnectionManager()
            
            # Test the connection
            temp_session_id = f"test_{int(time.time())}"
            temp_manager.create_connection(temp_session_id, {**connection_config, 'database_type': database_type.value})
            
            # Get the connection and test it
            connection = temp_manager.get_connection(temp_session_id)
            if connection:
                # Test a simple query
                with connection.connect() as conn:
                    conn.execute(text("SELECT 1"))
                
                # Clean up
                temp_manager.close_connection(temp_session_id)
                
                return {
                    "success": True,
                    "database_type": database_type.value,
                    "message": "Connection test successful"
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to establish connection",
                    "database_type": database_type.value
                }
                
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "database_type": database_type.value
            }
    
    def create_session(self, user_id: str, title: str, description: str, 
                      database_type: DatabaseType, connection_config: Dict[str, Any]) -> DatabaseSessionResponse:
        """Create a new database chat session."""
        db = SessionLocal()
        try:
            # Create encrypted connection
            encrypted_config = self.connection_manager.create_connection(
                f"session_{user_id}_{int(time.time())}", 
                {**connection_config, 'database_type': database_type.value}
            )
            
            # Create session record
            session = DatabaseChatSession(
                id=f"db_session_{int(time.time())}_{hashlib.md5(f'{user_id}_{title}'.encode()).hexdigest()[:8]}",
                user_id=user_id,
                title=title,
                description=description,
                database_type=database_type.value,
                connection_config={'encrypted': encrypted_config}
            )
            
            db.add(session)
            db.commit()
            db.refresh(session)
            
            logger.info(f"Database session created: {session.id}")
            return DatabaseSessionResponse(
                id=session.id,
                title=session.title,
                description=session.description,
                database_type=DatabaseType(session.database_type),
                is_active=session.is_active,
                created_at=session.created_at,
                updated_at=session.updated_at
            )
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create database session: {e}")
            raise
        finally:
            db.close()
    
    def execute_query(self, session_id: str, query: str, user_id: str, 
                     max_rows: int = 1000, explain_only: bool = False, 
                     safe_mode: bool = True) -> QueryResult:
        """Execute a database query."""
        db = SessionLocal()
        start_time = time.time()
        
        try:
            # Get session
            session = db.query(DatabaseChatSession).filter(
                DatabaseChatSession.id == session_id,
                DatabaseChatSession.user_id == user_id
            ).first()
            
            if not session:
                raise ValueError("Session not found or access denied")
            
            # Analyze query
            query_type = self.query_analyzer.detect_query_type(query)
            
            # Validate safety
            is_safe, safety_message = self.query_analyzer.validate_query_safety(query, safe_mode)
            if not is_safe:
                return QueryResult(
                    success=False,
                    error_message=f"Query blocked for safety: {safety_message}",
                    query_type=query_type,
                    sql_query=query
                )
            
            # Get database connection
            connection = self.connection_manager.get_connection(session_id)
            
            # Execute query
            if explain_only:
                if session.database_type == 'postgresql':
                    explain_query = f"EXPLAIN {query}"
                else:
                    explain_query = f"EXPLAIN {query}"
                query = explain_query
            
            with connection.connect() as conn:
                result = conn.execute(text(query))
                
                if explain_only or query_type == QueryType.SELECT:
                    # Fetch results
                    rows = result.fetchall()
                    columns = list(result.keys()) if hasattr(result, 'keys') else []
                    
                    # Convert to list of dicts
                    data = []
                    for row in rows[:max_rows]:
                        data.append(dict(row._mapping))
                    
                    execution_time = int((time.time() - start_time) * 1000)
                    
                    # Save query record
                    query_record = DatabaseQuery(
                        id=f"query_{int(time.time())}_{hashlib.md5(query.encode()).hexdigest()[:8]}",
                        session_id=session_id,
                        user_id=user_id,
                        query_text=query,
                        query_type=query_type.value,
                        sql_query=query,
                        execution_time_ms=execution_time,
                        rows_affected=len(data),
                        success=True,
                        result_data=self._make_json_serializable(data[:100] if len(data) > 100 else data),  # Limit stored results
                    )
                    
                    db.add(query_record)
                    db.commit()
                    
                    return QueryResult(
                        success=True,
                        data=self._make_json_serializable(data),
                        columns=columns,
                        row_count=len(data),
                        execution_time_ms=execution_time,
                        query_type=query_type,
                        sql_query=query
                    )
                else:
                    # For non-SELECT queries
                    execution_time = int((time.time() - start_time) * 1000)
                    
                    query_record = DatabaseQuery(
                        id=f"query_{int(time.time())}_{hashlib.md5(query.encode()).hexdigest()[:8]}",
                        session_id=session_id,
                        user_id=user_id,
                        query_text=query,
                        query_type=query_type.value,
                        sql_query=query,
                        execution_time_ms=execution_time,
                        rows_affected=result.rowcount if hasattr(result, 'rowcount') else 0,
                        success=True
                    )
                    
                    db.add(query_record)
                    db.commit()
                    
                    return QueryResult(
                        success=True,
                        row_count=result.rowcount if hasattr(result, 'rowcount') else 0,
                        execution_time_ms=execution_time,
                        query_type=query_type,
                        sql_query=query
                    )
                    
        except SQLAlchemyError as e:
            execution_time = int((time.time() - start_time) * 1000)
            error_msg = str(e)
            
            # Save failed query
            query_record = DatabaseQuery(
                id=f"query_{int(time.time())}_{hashlib.md5(query.encode()).hexdigest()[:8]}",
                session_id=session_id,
                user_id=user_id,
                query_text=query,
                query_type=query_type.value,
                sql_query=query,
                execution_time_ms=execution_time,
                success=False,
                error_message=error_msg
            )
            
            db.add(query_record)
            db.commit()
            
            logger.error(f"Query execution failed: {error_msg}")
            return QueryResult(
                success=False,
                error_message=error_msg,
                query_type=query_type,
                sql_query=query,
                execution_time_ms=execution_time
            )
            
        except Exception as e:
            logger.error(f"Unexpected error in query execution: {e}")
            return QueryResult(
                success=False,
                error_message=f"Unexpected error: {str(e)}",
                query_type=query_type,
                sql_query=query
            )
        finally:
            db.close()
    
    def process_natural_language_query(self, session_id: str, natural_language: str, 
                                       user_id: str, context: str = None, 
                                       max_rows: int = 1000) -> QueryResult:
        """Process natural language query into SQL and execute."""
        db = SessionLocal()
        
        try:
            # Get session
            session = db.query(DatabaseChatSession).filter(
                DatabaseChatSession.id == session_id,
                DatabaseChatSession.user_id == user_id
            ).first()
            
            if not session:
                raise ValueError("Session not found or access denied")
            
            # Get schema information for better NL processing
            schema_info = self.get_database_schema(session_id, user_id)
            
            # Convert natural language to SQL
            sql_query = self.nl_processor.process_natural_language(natural_language, schema_info)
            
            # Execute the generated SQL
            query_result = self.execute_query(session_id, sql_query, user_id, max_rows)
            
            # If query was successful, interpret the results
            if query_result.success and query_result.data:
                # Ensure data is JSON serializable for interpretation
                serializable_data = self._make_json_serializable(query_result.data)
                interpreted_results = self.nl_processor.interpret_query_results(
                    natural_language, sql_query, serializable_data, schema_info
                )
                
                # Add interpretation to the result
                query_result.natural_language_summary = interpreted_results
                query_result.sql_query = sql_query  # Show the SQL that was executed
            
            return query_result
            
        except Exception as e:
            logger.error(f"Natural language processing failed: {e}")
            return QueryResult(
                success=False,
                error_message=f"Natural language processing failed: {str(e)}"
            )
        finally:
            db.close()
    
    def get_database_schema(self, session_id: str, user_id: str, table_name: str = None) -> List[Dict]:
        """Get database schema information using advanced schema manager."""
        db = SessionLocal()
        
        try:
            # Get session
            session = db.query(DatabaseChatSession).filter(
                DatabaseChatSession.id == session_id,
                DatabaseChatSession.user_id == user_id
            ).first()
            
            if not session:
                raise ValueError("Session not found or access denied")
            
            # Get connection
            connection = self.connection_manager.get_connection(session_id)
            
            # Use the advanced schema manager for proper introspection
            from app.modules.chat_database.schema_manager import AdvancedSchemaManager
            schema_manager = AdvancedSchemaManager()
            
            # Get comprehensive schema information using sync method
            schema_data = schema_manager.introspect_database_sync(connection, session_id)
            
            # Filter by table_name if specified
            if table_name and 'tables' in schema_data:
                schema_data['tables'] = [
                    table for table in schema_data['tables'] 
                    if table.get('table_name') == table_name
                ]
            
            return schema_data
                
        except Exception as e:
            logger.error(f"Failed to get database schema: {e}")
            return []
        finally:
            db.close()
    
    def get_session_stats(self, user_id: str) -> DatabaseStatsResponse:
        """Get database chat statistics for user."""
        db = SessionLocal()
        
        try:
            # Get session counts
            total_sessions = db.query(DatabaseChatSession).filter(
                DatabaseChatSession.user_id == user_id
            ).count()
            
            active_sessions = db.query(DatabaseChatSession).filter(
                DatabaseChatSession.user_id == user_id,
                DatabaseChatSession.is_active == True
            ).count()
            
            # Get query counts
            total_queries = db.query(DatabaseQuery).filter(
                DatabaseQuery.user_id == user_id
            ).count()
            
            successful_queries = db.query(DatabaseQuery).filter(
                DatabaseQuery.user_id == user_id,
                DatabaseQuery.success == True
            ).count()
            
            failed_queries = total_queries - successful_queries
            
            # Get average execution time
            avg_time_result = db.query(DatabaseQuery).filter(
                DatabaseQuery.user_id == user_id,
                DatabaseQuery.success == True,
                DatabaseQuery.execution_time_ms.isnot(None)
            ).with_entities(
                db.func.avg(DatabaseQuery.execution_time_ms)
            ).scalar()
            
            avg_execution_time = float(avg_time_result) if avg_time_result else None
            
            return DatabaseStatsResponse(
                total_sessions=total_sessions,
                active_sessions=active_sessions,
                total_queries=total_queries,
                successful_queries=successful_queries,
                failed_queries=failed_queries,
                avg_execution_time_ms=avg_execution_time,
                most_used_tables=[],  # TODO: Implement table usage tracking
                query_types_distribution={}  # TODO: Implement query type distribution
            )
            
        except Exception as e:
            logger.error(f"Failed to get session stats: {e}")
            raise
        finally:
            db.close()
