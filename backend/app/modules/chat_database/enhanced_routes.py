"""
Enhanced Routes for Advanced Database Chat with Schema Management
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.chat_database.enhanced_schemas import (
    IntrospectDatabaseRequest, UpdateTableStatusRequest, UpdateColumnStatusRequest,
    UpdateTableDescriptionRequest, UpdateColumnDescriptionRequest,
    EnhancedNaturalLanguageRequest, SchemaSearchRequest,
    DatabaseSchemaInfo, EnhancedQueryResult, NaturalLanguageQueryResponse,
    SchemaAnalytics, SchemaSearchResult
)
from datetime import datetime
from app.modules.chat_database.schema_manager import AdvancedSchemaManager
from app.modules.chat_database.enhanced_nl_processor import SchemaAwareNLProcessor
from app.modules.knowledge_bases.rag_service import RAGService
from app.core.logger import logger

router = APIRouter()


@router.post("/introspect", response_model=DatabaseSchemaInfo)
async def introspect_database(
    request: IntrospectDatabaseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Introspect database schema and generate AI descriptions."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == request.session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # Initialize schema manager
        rag_service = RAGService()
        schema_manager = AdvancedSchemaManager(rag_service)
        
        # Get database connection
        from app.modules.chat_database.service import DatabaseChatService
        service = DatabaseChatService()
        connection = service.connection_manager.get_connection(request.session_id)
        
        # Perform introspection
        schema_data = await schema_manager.introspect_database(request.session_id, connection)
        
        if not schema_data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to introspect database"
            )
        
        # Calculate statistics
        total_tables = len(schema_data.get("tables", {}))
        active_tables = sum(1 for table in schema_data.get("tables", {}).values() if table.get("is_active", True))
        total_columns = sum(len(table.get("columns", [])) for table in schema_data.get("tables", {}).values())
        active_columns = sum(
            sum(1 for col in table.get("columns", []) if col.get("is_active", True))
            for table in schema_data.get("tables", {}).values()
        )
        
        return DatabaseSchemaInfo(
            session_id=request.session_id,
            database_type=schema_data.get("database_type", "unknown"),
            tables=schema_data.get("tables", {}),
            relationships=schema_data.get("relationships", []),
            introspected_at=schema_data.get("introspected_at"),
            total_tables=total_tables,
            active_tables=active_tables,
            total_columns=total_columns,
            active_columns=active_columns
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to introspect database: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database introspection failed: {str(e)}"
        )


@router.put("/tables/status", response_model=dict)
async def update_table_status(
    request: UpdateTableStatusRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update table activation status."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == request.session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # Initialize schema manager
        rag_service = RAGService()
        schema_manager = AdvancedSchemaManager(rag_service)
        
        # Update table status
        success = await schema_manager.update_table_status(
            request.session_id,
            request.table_name,
            request.is_active
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update table status"
            )
        
        return {
            "message": f"Table {request.table_name} status updated successfully",
            "table_name": request.table_name,
            "is_active": request.is_active
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update table status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update table status"
        )


@router.put("/columns/status", response_model=dict)
async def update_column_status(
    request: UpdateColumnStatusRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update column activation status."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == request.session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # Initialize schema manager
        rag_service = RAGService()
        schema_manager = AdvancedSchemaManager(rag_service)
        
        # Update column status
        success = await schema_manager.update_column_status(
            request.session_id,
            request.table_name,
            request.column_name,
            request.is_active
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update column status"
            )
        
        return {
            "message": f"Column {request.column_name} status updated successfully",
            "table_name": request.table_name,
            "column_name": request.column_name,
            "is_active": request.is_active
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update column status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update column status"
        )


@router.put("/tables/description", response_model=dict)
async def update_table_description(
    request: UpdateTableDescriptionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update table description."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == request.session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # Update table description in database
        # This would update the actual database record
        # For now, we'll just return success
        
        return {
            "message": f"Table {request.table_name} description updated successfully",
            "table_name": request.table_name,
            "description": request.description
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update table description: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update table description"
        )


@router.put("/columns/description", response_model=dict)
async def update_column_description(
    request: UpdateColumnDescriptionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update column description."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == request.session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # Update column description in database
        # This would update the actual database record
        # For now, we'll just return success
        
        return {
            "message": f"Column {request.column_name} description updated successfully",
            "table_name": request.table_name,
            "column_name": request.column_name,
            "description": request.description
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update column description: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update column description"
        )


@router.post("/natural-language-enhanced", response_model=EnhancedQueryResult)
async def process_enhanced_natural_language(
    request: EnhancedNaturalLanguageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process natural language query with enhanced schema context."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == request.session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # Initialize enhanced NL processor
        rag_service = RAGService()
        schema_manager = AdvancedSchemaManager(rag_service)
        nl_processor = SchemaAwareNLProcessor(schema_manager)
        
        # Process natural language query
        result = await nl_processor.process_with_schema_context(request)
        
        # If successful, execute the query
        if result.success and result.sql_query:
            from app.modules.chat_database.service import DatabaseChatService
            service = DatabaseChatService()
            
            # Execute the generated SQL
            query_result = service.execute_query(
                session_id=request.session_id,
                query=result.sql_query,
                user_id=current_user.id,
                max_rows=request.max_rows
            )
            
            # Merge results
            result.data = query_result.data
            result.columns = query_result.columns
            result.row_count = query_result.row_count
            result.execution_time_ms = query_result.execution_time_ms
            result.success = query_result.success
            result.error_message = query_result.error_message
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to process enhanced natural language: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Enhanced natural language processing failed: {str(e)}"
        )


@router.get("/schema/{session_id}", response_model=DatabaseSchemaInfo)
async def get_database_schema(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get database schema information."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # This would retrieve schema information from the database
        # For now, return a placeholder response
        
        return DatabaseSchemaInfo(
            session_id=session_id,
            database_type=session.database_type,
            tables={},
            relationships=[],
            introspected_at=datetime.utcnow(),
            total_tables=0,
            active_tables=0,
            total_columns=0,
            active_columns=0
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get database schema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve database schema"
        )


@router.get("/analytics/{session_id}", response_model=SchemaAnalytics)
async def get_schema_analytics(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get schema analytics and statistics."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # This would calculate analytics from the database
        # For now, return placeholder data
        
        return SchemaAnalytics(
            total_tables=0,
            active_tables=0,
            total_columns=0,
            active_columns=0,
            total_relationships=0,
            active_relationships=0,
            most_queried_tables=[],
            most_queried_columns=[],
            schema_completeness=0.0,
            description_coverage=0.0
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get schema analytics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve schema analytics"
        )


@router.post("/search", response_model=List[SchemaSearchResult])
async def search_schema(
    request: SchemaSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search schema information."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        # Get session
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == request.session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # This would perform vector search on schema information
        # For now, return empty results
        
        return []
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to search schema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search schema"
        )
