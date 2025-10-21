"""
Enhanced Natural Language Processor with Schema Context
"""
import re
import json
from typing import Dict, List, Optional, Any, Tuple
from app.core.logger import logger
from app.modules.chat_database.schema_manager import AdvancedSchemaManager
from app.modules.chat_database.enhanced_schemas import (
    EnhancedNaturalLanguageRequest, EnhancedQueryResult, SchemaContextResponse,
    QueryIntent, RelationshipInfo
)


class SchemaAwareNLProcessor:
    """Enhanced natural language processor with schema context."""
    
    def __init__(self, schema_manager: AdvancedSchemaManager):
        self.schema_manager = schema_manager
        self.common_patterns = {
            # Basic patterns
            r'show me all (.+)': r'SELECT * FROM \1',
            r'list all (.+)': r'SELECT * FROM \1',
            r'count (.+)': r'SELECT COUNT(*) FROM \1',
            r'find (.+) where (.+)': r'SELECT * FROM \1 WHERE \2',
            r'get (.+) from (.+)': r'SELECT \1 FROM \2',
            
            # Advanced patterns with schema awareness
            r'how many (.+) are there': r'SELECT COUNT(*) FROM \1',
            r'what is the total (.+)': r'SELECT SUM(\1) FROM \2',
            r'what is the average (.+)': r'SELECT AVG(\1) FROM \2',
            r'what is the maximum (.+)': r'SELECT MAX(\1) FROM \2',
            r'what is the minimum (.+)': r'SELECT MIN(\1) FROM \2',
            r'group (.+) by (.+)': r'SELECT \2, COUNT(*) FROM \1 GROUP BY \2',
            r'order (.+) by (.+)': r'SELECT * FROM \1 ORDER BY \2',
        }
    
    async def process_with_schema_context(self, request: EnhancedNaturalLanguageRequest) -> EnhancedQueryResult:
        """Process natural language query with schema context."""
        try:
            # Get schema context
            schema_context = None
            if request.include_schema_context:
                schema_context = await self._get_schema_context(
                    request.session_id, 
                    request.natural_language
                )
            
            # Analyze query intent
            query_intent = self._analyze_query_intent(request.natural_language)
            
            # Generate SQL with schema awareness
            sql_query = await self._generate_schema_aware_sql(
                request.natural_language,
                schema_context,
                request.session_id
            )
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence_score(
                request.natural_language,
                sql_query,
                schema_context
            )
            
            # Check if confidence meets threshold
            if confidence_score < request.confidence_threshold:
                return EnhancedQueryResult(
                    success=False,
                    error_message=f"Confidence score {confidence_score}% is below threshold {request.confidence_threshold}%",
                    natural_language_query=request.natural_language,
                    confidence_score=confidence_score,
                    schema_context=schema_context
                )
            
            # Extract business context
            business_context = self._extract_business_context(
                request.natural_language,
                schema_context
            )
            
            # Identify used tables and columns
            used_tables, used_columns = self._identify_used_entities(
                sql_query,
                schema_context
            )
            
            return EnhancedQueryResult(
                success=True,
                sql_query=sql_query,
                natural_language_query=request.natural_language,
                query_type=query_intent.value,
                query_intent=query_intent,
                schema_context=schema_context,
                confidence_score=confidence_score,
                business_context=business_context,
                used_tables=used_tables,
                used_columns=used_columns
            )
            
        except Exception as e:
            logger.error(f"Failed to process natural language with schema context: {e}")
            return EnhancedQueryResult(
                success=False,
                error_message=f"Processing failed: {str(e)}",
                natural_language_query=request.natural_language
            )
    
    async def _get_schema_context(self, session_id: str, query: str) -> Optional[SchemaContextResponse]:
        """Get relevant schema context for the query."""
        try:
            # Get schema context from vector database
            context_text = await self.schema_manager.get_schema_context_for_query(session_id, query)
            
            if not context_text:
                return None
            
            # Parse context to extract relevant information
            relevant_tables = self._extract_tables_from_context(context_text)
            relevant_columns = self._extract_columns_from_context(context_text)
            relationships = self._extract_relationships_from_context(context_text)
            
            return SchemaContextResponse(
                relevant_tables=relevant_tables,
                relevant_columns=relevant_columns,
                relationships=relationships,
                context_summary=context_text,
                confidence_score=85  # Default confidence for schema context
            )
            
        except Exception as e:
            logger.error(f"Failed to get schema context: {e}")
            return None
    
    def _analyze_query_intent(self, query: str) -> QueryIntent:
        """Analyze the intent of the natural language query."""
        query_lower = query.lower()
        
        # Intent patterns
        if any(word in query_lower for word in ['count', 'how many', 'number of']):
            return QueryIntent.ANALYTICS
        elif any(word in query_lower for word in ['total', 'sum', 'average', 'maximum', 'minimum']):
            return QueryIntent.ANALYTICS
        elif any(word in query_lower for word in ['report', 'summary', 'overview']):
            return QueryIntent.REPORTING
        elif any(word in query_lower for word in ['show', 'list', 'get', 'find', 'search']):
            return QueryIntent.SELECT
        elif any(word in query_lower for word in ['add', 'create', 'insert']):
            return QueryIntent.INSERT
        elif any(word in query_lower for word in ['update', 'modify', 'change']):
            return QueryIntent.UPDATE
        elif any(word in query_lower for word in ['delete', 'remove']):
            return QueryIntent.DELETE
        else:
            return QueryIntent.EXPLORATION
    
    async def _generate_schema_aware_sql(self, query: str, schema_context: Optional[SchemaContextResponse], session_id: str) -> str:
        """Generate SQL query with schema awareness."""
        try:
            # Start with basic pattern matching
            sql_query = self._apply_basic_patterns(query)
            
            # Enhance with schema context
            if schema_context:
                sql_query = self._enhance_with_schema_context(sql_query, schema_context)
            
            # Validate and refine the query
            sql_query = self._validate_and_refine_query(sql_query, schema_context)
            
            return sql_query
            
        except Exception as e:
            logger.error(f"Failed to generate schema-aware SQL: {e}")
            return f"SELECT * FROM {query.replace(' ', '_')} LIMIT 100"
    
    def _apply_basic_patterns(self, query: str) -> str:
        """Apply basic pattern matching to convert natural language to SQL."""
        query_lower = query.lower().strip()
        
        for pattern, sql_template in self.common_patterns.items():
            match = re.search(pattern, query_lower)
            if match:
                return sql_template.format(*match.groups())
        
        # Default fallback
        return f"SELECT * FROM {query_lower.replace(' ', '_')} LIMIT 100"
    
    def _enhance_with_schema_context(self, sql_query: str, schema_context: SchemaContextResponse) -> str:
        """Enhance SQL query with schema context."""
        try:
            # If we have relevant tables, use them
            if schema_context.relevant_tables:
                # Replace generic table names with actual table names
                for table in schema_context.relevant_tables:
                    if 'table_name' in sql_query.lower():
                        sql_query = sql_query.replace('table_name', table)
            
            # Add relevant columns if specified
            if schema_context.relevant_columns:
                # Enhance SELECT clauses with specific columns
                if 'SELECT *' in sql_query.upper():
                    columns = ', '.join(schema_context.relevant_columns[:5])  # Limit to 5 columns
                    sql_query = sql_query.replace('SELECT *', f'SELECT {columns}')
            
            return sql_query
            
        except Exception as e:
            logger.error(f"Failed to enhance with schema context: {e}")
            return sql_query
    
    def _validate_and_refine_query(self, sql_query: str, schema_context: Optional[SchemaContextResponse]) -> str:
        """Validate and refine the generated SQL query."""
        try:
            # Basic SQL validation
            if not sql_query.upper().startswith(('SELECT', 'INSERT', 'UPDATE', 'DELETE')):
                sql_query = f"SELECT * FROM {sql_query}"
            
            # Add LIMIT if not present
            if 'LIMIT' not in sql_query.upper():
                sql_query += " LIMIT 100"
            
            # Ensure proper formatting
            sql_query = sql_query.strip()
            
            return sql_query
            
        except Exception as e:
            logger.error(f"Failed to validate and refine query: {e}")
            return sql_query
    
    def _calculate_confidence_score(self, natural_language: str, sql_query: str, schema_context: Optional[SchemaContextResponse]) -> int:
        """Calculate confidence score for the generated SQL."""
        try:
            score = 50  # Base score
            
            # Increase score based on schema context
            if schema_context:
                score += 20
                if schema_context.relevant_tables:
                    score += 15
                if schema_context.relevant_columns:
                    score += 10
            
            # Increase score based on query complexity
            if 'WHERE' in sql_query.upper():
                score += 10
            if 'JOIN' in sql_query.upper():
                score += 15
            if 'GROUP BY' in sql_query.upper():
                score += 10
            if 'ORDER BY' in sql_query.upper():
                score += 5
            
            # Increase score based on natural language clarity
            if len(natural_language.split()) > 3:
                score += 10
            
            return min(score, 100)  # Cap at 100
            
        except Exception as e:
            logger.error(f"Failed to calculate confidence score: {e}")
            return 50
    
    def _extract_business_context(self, query: str, schema_context: Optional[SchemaContextResponse]) -> str:
        """Extract business context from the query."""
        try:
            context_parts = []
            
            # Extract business terms
            business_terms = {
                'customer': 'customer management',
                'order': 'order processing',
                'product': 'product catalog',
                'user': 'user management',
                'payment': 'payment processing',
                'inventory': 'inventory management',
                'sales': 'sales analytics',
                'report': 'reporting and analytics'
            }
            
            query_lower = query.lower()
            for term, context in business_terms.items():
                if term in query_lower:
                    context_parts.append(context)
            
            if context_parts:
                return f"Business context: {', '.join(context_parts)}"
            else:
                return "General database query"
                
        except Exception as e:
            logger.error(f"Failed to extract business context: {e}")
            return "General database query"
    
    def _identify_used_entities(self, sql_query: str, schema_context: Optional[SchemaContextResponse]) -> Tuple[List[str], List[str]]:
        """Identify tables and columns used in the query."""
        try:
            used_tables = []
            used_columns = []
            
            if schema_context:
                used_tables = schema_context.relevant_tables.copy()
                used_columns = schema_context.relevant_columns.copy()
            
            # Extract from SQL query
            # This is a simplified extraction - in production, use proper SQL parsing
            import re
            
            # Extract table names (simplified)
            table_matches = re.findall(r'FROM\s+(\w+)', sql_query.upper())
            used_tables.extend(table_matches)
            
            # Extract column names (simplified)
            column_matches = re.findall(r'SELECT\s+([^FROM]+)', sql_query.upper())
            if column_matches:
                columns = column_matches[0].split(',')
                used_columns.extend([col.strip() for col in columns if col.strip() != '*'])
            
            return list(set(used_tables)), list(set(used_columns))
            
        except Exception as e:
            logger.error(f"Failed to identify used entities: {e}")
            return [], []
    
    def _extract_tables_from_context(self, context_text: str) -> List[str]:
        """Extract table names from context text."""
        try:
            # Simple extraction - in production, use more sophisticated parsing
            tables = []
            lines = context_text.split('\n')
            for line in lines:
                if 'Table:' in line:
                    table_name = line.split('Table:')[1].strip().split()[0]
                    tables.append(table_name)
            return tables
        except Exception as e:
            logger.error(f"Failed to extract tables from context: {e}")
            return []
    
    def _extract_columns_from_context(self, context_text: str) -> List[str]:
        """Extract column names from context text."""
        try:
            columns = []
            lines = context_text.split('\n')
            for line in lines:
                if 'Column:' in line:
                    column_name = line.split('Column:')[1].strip().split()[0]
                    columns.append(column_name)
            return columns
        except Exception as e:
            logger.error(f"Failed to extract columns from context: {e}")
            return []
    
    def _extract_relationships_from_context(self, context_text: str) -> List[RelationshipInfo]:
        """Extract relationships from context text."""
        try:
            relationships = []
            # This is a simplified extraction
            # In production, parse the context more thoroughly
            return relationships
        except Exception as e:
            logger.error(f"Failed to extract relationships from context: {e}")
            return []
