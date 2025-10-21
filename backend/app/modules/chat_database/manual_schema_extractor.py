"""
Manual Schema Extraction using Ollama Models
"""
import json
import asyncio
from typing import Dict, List, Any, Optional
from app.core.logger import logger
from app.shared.ollama_client import ollama_client
from app.core.config import settings


class ManualSchemaExtractor:
    """Extract database schema using Ollama models for manual analysis."""
    
    def __init__(self):
        self.ollama_client = ollama_client
        self.default_model = settings.OLLAMA_MODEL or "llama3.2"
    
    async def extract_schema_with_ollama(self, session_id: str, database_info: Dict[str, Any]) -> Dict[str, Any]:
        """Extract schema information using Ollama model."""
        try:
            # First, get the actual database schema using the schema manager
            from app.modules.chat_database.schema_manager import AdvancedSchemaManager
            from app.modules.chat_database.service import DatabaseChatService
            from app.core.database import SessionLocal
            
            # Get database connection
            db = SessionLocal()
            try:
                service = DatabaseChatService()
                connection = service.connection_manager.get_connection(session_id)
                
                if not connection:
                    logger.error(f"No database connection found for session {session_id}")
                    logger.info(f"Attempting fallback schema extraction for session {session_id}")
                    # Try to create a fallback schema extraction without real database connection
                    return await self._create_fallback_schema_extraction(session_id, database_info)
                
                # Use the advanced schema manager to get real schema data
                # Create a minimal RAG service for schema introspection
                from app.modules.knowledge_bases.rag_service import RAGService
                rag_service = RAGService()
                schema_manager = AdvancedSchemaManager(rag_service)
                real_schema_data = schema_manager.introspect_database_sync(connection, session_id)
                
                # Now prepare context with real schema data
                context = self._prepare_schema_context_with_real_data(real_schema_data)
                
                # Create prompt for schema extraction
                prompt = self._create_schema_extraction_prompt(context)
                
                # Use Ollama to analyze the database structure
                response = await self._query_ollama_for_schema(prompt)
                
                # Parse the response and enhance with real data
                schema_data = self._parse_ollama_response(response, database_info)
                schema_data = self._enhance_with_real_schema_data(schema_data, real_schema_data)
                
                # Ensure the final result is JSON serializable
                final_result = self._make_json_serializable(schema_data)
                
                logger.info(f"Schema extracted for session {session_id} using Ollama model {self.default_model}")
                return final_result
                
            finally:
                db.close()
            
        except Exception as e:
            logger.error(f"Failed to extract schema with Ollama: {e}")
            # Return a more detailed error response
            return {
                "session_id": session_id,
                "extraction_method": "ollama_manual_error",
                "error": str(e),
                "error_type": type(e).__name__,
                "database_connection": "failed",
                "fallback_reason": f"Error in schema extraction: {str(e)}"
            }
    
    def _prepare_schema_context(self, database_info: Dict[str, Any]) -> str:
        """Prepare context information for schema extraction."""
        context_parts = []
        
        # Database type and connection info
        context_parts.append(f"Database Type: {database_info.get('database_type', 'Unknown')}")
        context_parts.append(f"Database Name: {database_info.get('database_name', 'Unknown')}")
        
        # Add any available table information
        if 'tables' in database_info:
            context_parts.append("Available Tables:")
            for table in database_info['tables']:
                context_parts.append(f"  - {table.get('table_name', 'Unknown')}")
        
        # Add any available column information
        if 'columns' in database_info:
            context_parts.append("Available Columns:")
            for column in database_info['columns']:
                context_parts.append(f"  - {column.get('column_name', 'Unknown')} ({column.get('data_type', 'Unknown')})")
        
        return "\n".join(context_parts)
    
    def _prepare_schema_context_with_real_data(self, real_schema_data: Dict[str, Any]) -> str:
        """Prepare context information using real database schema data."""
        context_parts = []
        
        # Database type and basic info
        context_parts.append(f"Database Type: {real_schema_data.get('database_type', 'Unknown')}")
        context_parts.append(f"Session ID: {real_schema_data.get('session_id', 'Unknown')}")
        context_parts.append(f"Introspected At: {real_schema_data.get('introspected_at', 'Unknown')}")
        
        # Add real table information
        if 'tables' in real_schema_data and real_schema_data['tables']:
            context_parts.append("\n=== REAL DATABASE SCHEMA ===")
            context_parts.append(f"Found {len(real_schema_data['tables'])} tables:")
            
            for table in real_schema_data['tables']:
                table_name = table.get('table_name', 'Unknown')
                table_type = table.get('table_type', 'BASE TABLE')
                context_parts.append(f"\n--- Table: {table_name} ({table_type}) ---")
                
                # Add columns
                columns = table.get('columns', [])
                if columns:
                    context_parts.append("Columns:")
                    for col in columns:
                        col_name = col.get('column_name', 'Unknown')
                        col_type = col.get('data_type', 'Unknown')
                        nullable = col.get('is_nullable', False)
                        default = col.get('column_default', '')
                        
                        col_info = f"  - {col_name}: {col_type}"
                        if nullable:
                            col_info += " (nullable)"
                        if default:
                            col_info += f" (default: {default})"
                        context_parts.append(col_info)
                
                # Add relationships
                relationships = table.get('relationships', [])
                if relationships:
                    context_parts.append("Relationships:")
                    for rel in relationships:
                        context_parts.append(f"  - {rel}")
                
                # Add sample data
                sample_data = table.get('sample_data', [])
                if sample_data:
                    context_parts.append(f"Sample Data ({len(sample_data)} rows):")
                    for i, row in enumerate(sample_data[:3]):  # Show first 3 rows
                        context_parts.append(f"  Row {i+1}: {row}")
        
        return "\n".join(context_parts)
    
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
        elif hasattr(obj, '__dict__'):
            # Convert objects with __dict__ to dictionaries
            return self._make_json_serializable(obj.__dict__)
        else:
            # Convert everything else to string
            return str(obj)
    
    def _enhance_with_real_schema_data(self, ai_schema_data: Dict[str, Any], real_schema_data: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance AI-generated schema data with real database information."""
        try:
            # Ensure all data is JSON serializable
            serializable_real_data = self._make_json_serializable(real_schema_data)
            
            enhanced_data = {
                **ai_schema_data,
                "real_schema_data": serializable_real_data,
                "database_type": str(real_schema_data.get('database_type', '')),
                "introspected_at": str(real_schema_data.get('introspected_at', '')),
                "extraction_method": "ollama_manual_with_real_data"
            }
            
            # Enhance tables with real data
            if 'tables' in real_schema_data and 'tables' in ai_schema_data:
                enhanced_tables = {}
                
                for table_name, ai_table_info in ai_schema_data['tables'].items():
                    # Find corresponding real table data
                    real_table_data = None
                    for real_table in real_schema_data['tables']:
                        if real_table.get('table_name') == table_name:
                            real_table_data = real_table
                            break
                    
                    if real_table_data:
                        # Ensure all real table data is serializable
                        serializable_real_table = self._make_json_serializable(real_table_data)
                        
                        enhanced_tables[table_name] = {
                            **ai_table_info,
                            "real_columns": serializable_real_table.get('columns', []),
                            "real_relationships": serializable_real_table.get('relationships', []),
                            "real_sample_data": serializable_real_table.get('sample_data', []),
                            "table_type": str(real_table_data.get('table_type', 'BASE TABLE')),
                            "is_active": True
                        }
                    else:
                        enhanced_tables[table_name] = ai_table_info
                
                enhanced_data['tables'] = enhanced_tables
            
            return enhanced_data
            
        except Exception as e:
            logger.error(f"Failed to enhance with real schema data: {e}")
            return ai_schema_data
    
    async def _create_fallback_schema_extraction(self, session_id: str, database_info: Dict[str, Any]) -> Dict[str, Any]:
        """Create a fallback schema extraction when database connection is not available."""
        try:
            logger.info(f"Creating fallback schema extraction for session {session_id}")
            
            # Create a basic context from database info
            context = self._prepare_schema_context(database_info)
            
            # Create prompt for schema extraction
            prompt = self._create_schema_extraction_prompt(context)
            
            # Use Ollama to analyze the database structure
            response = await self._query_ollama_for_schema(prompt)
            
            # Parse the response
            schema_data = self._parse_ollama_response(response, database_info)
            
            # Add fallback metadata
            schema_data.update({
                "extraction_method": "ollama_manual_fallback",
                "database_connection": "not_available",
                "fallback_reason": "No database connection found",
                "session_id": session_id
            })
            
            # Ensure fallback result is JSON serializable
            final_fallback_result = self._make_json_serializable(schema_data)
            
            logger.info(f"Fallback schema extraction completed for session {session_id}")
            return final_fallback_result
            
        except Exception as e:
            logger.error(f"Failed to create fallback schema extraction: {e}")
            return {
                "session_id": session_id,
                "extraction_method": "ollama_manual_error",
                "error": str(e),
                "database_connection": "not_available",
                "fallback_reason": "Error in fallback extraction"
            }
    
    def _create_schema_extraction_prompt(self, context: str) -> str:
        """Create a comprehensive prompt for schema extraction."""
        return f"""
You are a database schema analysis expert. Based on the following database information, please provide a comprehensive schema analysis:

{context}

Please analyze this database and provide:

1. **Database Overview**: A clear description of what this database is used for
2. **Table Analysis**: For each table, provide:
   - Business purpose and description
   - Key columns and their purposes
   - Relationships with other tables
   - Common use cases and queries
3. **Column Analysis**: For important columns, provide:
   - Business meaning and purpose
   - Data patterns and constraints
   - Usage in queries and reports
4. **Relationship Mapping**: Identify and describe:
   - Primary keys and foreign keys
   - Table relationships
   - Data flow and dependencies
5. **Query Patterns**: Suggest common query patterns and use cases
6. **Business Context**: Explain how this database supports business operations

Format your response as a structured JSON object with the following structure:
{{
    "database_overview": "Description of the database purpose",
    "tables": {{
        "table_name": {{
            "description": "Table description",
            "business_purpose": "Business purpose",
            "columns": {{
                "column_name": {{
                    "description": "Column description",
                    "business_purpose": "Business purpose",
                    "data_type": "Data type",
                    "is_primary_key": false,
                    "is_foreign_key": false,
                    "relationships": []
                }}
            }},
            "relationships": [],
            "common_queries": []
        }}
    }},
    "relationships": [],
    "query_patterns": [],
    "business_context": "Overall business context"
}}

Provide a detailed, professional analysis that would help users understand and query this database effectively.
"""
    
    async def _query_ollama_for_schema(self, prompt: str) -> str:
        """Query Ollama model for schema analysis."""
        try:
            # Prepare messages for chat API
            messages = [
                {"role": "system", "content": "You are a database schema analysis expert. Provide detailed, structured analysis of database schemas."},
                {"role": "user", "content": prompt}
            ]
            
            # Use the chat API with proper parameters
            response = await self.ollama_client.generate_chat_response(
                messages=messages,
                stream=False,
                temperature=0.3,  # Lower temperature for more consistent results
                max_tokens=4000  # Allow for detailed responses
            )
            
            if response:
                return response
            else:
                logger.warning("Empty or invalid response from Ollama")
                return ""
                
        except Exception as e:
            logger.error(f"Failed to query Ollama for schema: {e}")
            logger.error(f"Ollama error type: {type(e).__name__}")
            logger.error(f"Ollama error details: {str(e)}")
            return ""
    
    def _parse_ollama_response(self, response: str, database_info: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Ollama response and structure it properly."""
        try:
            # Try to extract JSON from the response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed_data = json.loads(json_str)
                
                # Enhance with actual database information
                enhanced_data = self._enhance_with_database_info(parsed_data, database_info)
                return enhanced_data
            else:
                # Fallback: create a basic structure from the text response
                return self._create_fallback_schema(response, database_info)
                
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from Ollama response: {e}")
            return self._create_fallback_schema(response, database_info)
        except Exception as e:
            logger.error(f"Failed to parse Ollama response: {e}")
            return {}
    
    def _enhance_with_database_info(self, parsed_data: Dict[str, Any], database_info: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance parsed data with actual database information."""
        try:
            # Add metadata
            enhanced_data = {
                "session_id": database_info.get('session_id'),
                "database_type": database_info.get('database_type'),
                "extraction_method": "ollama_manual",
                "model_used": self.default_model,
                "extracted_at": database_info.get('extracted_at'),
                **parsed_data
            }
            
            # Enhance tables with actual database structure if available
            if 'tables' in database_info and 'tables' in parsed_data:
                for table_name, table_info in database_info['tables'].items():
                    if table_name in parsed_data['tables']:
                        # Merge AI analysis with actual structure
                        enhanced_data['tables'][table_name].update({
                            'actual_columns': table_info.get('columns', []),
                            'table_type': table_info.get('table_type'),
                            'is_active': True
                        })
            
            return enhanced_data
            
        except Exception as e:
            logger.error(f"Failed to enhance with database info: {e}")
            return parsed_data
    
    def _create_fallback_schema(self, response: str, database_info: Dict[str, Any]) -> Dict[str, Any]:
        """Create a fallback schema structure when JSON parsing fails."""
        try:
            # Extract key information from text response
            lines = response.split('\n')
            
            fallback_schema = {
                "session_id": database_info.get('session_id'),
                "database_type": database_info.get('database_type'),
                "extraction_method": "ollama_manual_fallback",
                "model_used": self.default_model,
                "database_overview": "Database schema analyzed using Ollama model",
                "tables": {},
                "relationships": [],
                "query_patterns": [],
                "business_context": "Manual analysis completed",
                "raw_response": response
            }
            
            # Try to extract table information from the response
            current_table = None
            for line in lines:
                line = line.strip()
                if line.startswith('Table:') or line.startswith('- '):
                    table_name = line.replace('Table:', '').replace('- ', '').strip()
                    if table_name:
                        current_table = table_name
                        fallback_schema['tables'][table_name] = {
                            "description": f"Table {table_name} as described by AI analysis",
                            "business_purpose": "Purpose determined by AI analysis",
                            "columns": {},
                            "relationships": [],
                            "common_queries": []
                        }
            
            return fallback_schema
            
        except Exception as e:
            logger.error(f"Failed to create fallback schema: {e}")
            return {
                "session_id": database_info.get('session_id'),
                "database_type": database_info.get('database_type'),
                "extraction_method": "ollama_manual_error",
                "error": str(e),
                "raw_response": response
            }
    
    async def extract_table_schema(self, session_id: str, table_name: str, table_structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract schema for a specific table using Ollama."""
        try:
            # Create focused prompt for table analysis
            prompt = f"""
Analyze this database table and provide a comprehensive description:

Table: {table_name}
Structure: {json.dumps(table_structure, indent=2)}

Please provide:
1. A clear description of what this table represents
2. The purpose of each column
3. Business logic and relationships
4. Common use cases and queries
5. Data patterns and constraints

Format as JSON with table description, column descriptions, and business context.
"""
            
            response = await self._query_ollama_for_schema(prompt)
            parsed_data = self._parse_ollama_response(response, {
                'session_id': session_id,
                'table_name': table_name
            })
            
            return parsed_data
            
        except Exception as e:
            logger.error(f"Failed to extract table schema: {e}")
            return {}
    
    async def extract_column_schema(self, session_id: str, table_name: str, column_info: Dict[str, Any]) -> Dict[str, Any]:
        """Extract schema for a specific column using Ollama."""
        try:
            # Create focused prompt for column analysis
            prompt = f"""
Analyze this database column and provide a comprehensive description:

Table: {table_name}
Column: {json.dumps(column_info, indent=2)}

Please provide:
1. What this column represents
2. The data it contains
3. Business purpose and usage
4. Constraints and rules
5. Example values and patterns

Format as JSON with column description and business context.
"""
            
            response = await self._query_ollama_for_schema(prompt)
            parsed_data = self._parse_ollama_response(response, {
                'session_id': session_id,
                'table_name': table_name,
                'column_name': column_info.get('column_name')
            })
            
            return parsed_data
            
        except Exception as e:
            logger.error(f"Failed to extract column schema: {e}")
            return {}
