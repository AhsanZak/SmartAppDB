"""
Chat Database Routes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.chat_database.schemas import (
    CreateDatabaseSessionRequest, UpdateDatabaseSessionRequest,
    ExecuteQueryRequest, NaturalLanguageQueryRequest, GetSchemaRequest,
    DatabaseSessionResponse, QueryResult, DatabaseSchemaResponse,
    DatabaseStatsResponse, DatabaseQueryResponse
)
from app.modules.chat_database.service import DatabaseChatService
from app.modules.chat_database.manual_schema_extractor import ManualSchemaExtractor
from app.core.logger import logger

router = APIRouter()


@router.get("/test-ollama")
async def test_ollama_connection(
    current_user: User = Depends(get_current_user)
):
    """Test Ollama connection for debugging."""
    try:
        from app.shared.ollama_client import ollama_client
        
        # Test simple Ollama connection
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello, please respond with 'Ollama is working'"}
        ]
        
        response = await ollama_client.generate_chat_response(
            messages=messages,
            stream=False,
            temperature=0.1,
            max_tokens=50
        )
        
        return {
            "success": True,
            "message": "Ollama connection successful",
            "response": response,
            "model": ollama_client.chat_model
        }
        
    except Exception as e:
        logger.error(f"Ollama test failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ollama connection failed: {str(e)}"
        )


@router.post("/test-connection")
async def test_database_connection(
    request: CreateDatabaseSessionRequest,
    current_user: User = Depends(get_current_user)
):
    """Test database connection before creating session."""
    try:
        service = DatabaseChatService()
        
        # Test the connection without creating a session
        test_result = service.test_connection(
            database_type=request.database_type,
            connection_config=request.connection_config.dict()
        )
        
        if test_result['success']:
            logger.info(f"Database connection test successful for user {current_user.id}")
            return {
                "success": True,
                "message": "Database connection successful",
                "database_type": test_result.get('database_type'),
                "connection_details": {
                    "host": request.connection_config.host,
                    "port": request.connection_config.port,
                    "database": request.connection_config.database,
                    "username": request.connection_config.username
                }
            }
        else:
            logger.warning(f"Database connection test failed for user {current_user.id}: {test_result.get('error')}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Database connection failed: {test_result.get('error')}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to test database connection: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to test database connection: {str(e)}"
        )


@router.post("/sessions", response_model=DatabaseSessionResponse)
async def create_database_session(
    request: CreateDatabaseSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new database chat session."""
    try:
        service = DatabaseChatService()
        session = service.create_session(
            user_id=current_user.id,
            title=request.title,
            description=request.description,
            database_type=request.database_type,
            connection_config=request.connection_config.dict()
        )
        
        logger.info(f"Database session created for user {current_user.id}: {session.id}")
        return session
        
    except Exception as e:
        logger.error(f"Failed to create database session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create database session: {str(e)}"
        )


@router.get("/sessions", response_model=List[DatabaseSessionResponse])
async def get_database_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all database chat sessions for the current user."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        sessions = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.user_id == current_user.id
        ).order_by(DatabaseChatSession.created_at.desc()).all()
        
        return [
            DatabaseSessionResponse(
                id=session.id,
                title=session.title,
                description=session.description,
                database_type=session.database_type,
                is_active=session.is_active,
                created_at=session.created_at,
                updated_at=session.updated_at,
                query_count=len(session.queries)
            )
            for session in sessions
        ]
        
    except Exception as e:
        logger.error(f"Failed to get database sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve database sessions"
        )


@router.get("/sessions/{session_id}", response_model=DatabaseSessionResponse)
async def get_database_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific database chat session."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        return DatabaseSessionResponse(
            id=session.id,
            title=session.title,
            description=session.description,
            database_type=session.database_type,
            is_active=session.is_active,
            created_at=session.created_at,
            updated_at=session.updated_at,
            query_count=len(session.queries)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get database session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve database session"
        )


@router.put("/sessions/{session_id}", response_model=DatabaseSessionResponse)
async def update_database_session(
    session_id: str,
    request: UpdateDatabaseSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a database chat session."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # Update fields
        if request.title is not None:
            session.title = request.title
        if request.description is not None:
            session.description = request.description
        if request.is_active is not None:
            session.is_active = request.is_active
        
        db.commit()
        db.refresh(session)
        
        return DatabaseSessionResponse(
            id=session.id,
            title=session.title,
            description=session.description,
            database_type=session.database_type,
            is_active=session.is_active,
            created_at=session.created_at,
            updated_at=session.updated_at,
            query_count=len(session.queries)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update database session: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update database session"
        )


@router.delete("/sessions/{session_id}")
async def delete_database_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a database chat session."""
    try:
        from app.modules.chat_database.models import DatabaseChatSession
        
        session = db.query(DatabaseChatSession).filter(
            DatabaseChatSession.id == session_id,
            DatabaseChatSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database session not found"
            )
        
        # Close connection if exists
        service = DatabaseChatService()
        try:
            service.connection_manager.close_connection(session_id)
        except:
            pass  # Connection might not exist
        
        # Delete related records (cascade should handle this, but let's be explicit)
        from app.modules.chat_database.models import DatabaseQuery
        db.query(DatabaseQuery).filter(DatabaseQuery.session_id == session_id).delete()
        
        db.delete(session)
        db.commit()
        
        logger.info(f"Database session {session_id} deleted by user {current_user.id}")
        return {"message": "Database session deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete database session: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete database session"
        )


@router.post("/execute", response_model=QueryResult)
async def execute_query(
    request: ExecuteQueryRequest,
    current_user: User = Depends(get_current_user)
):
    """Execute a SQL query."""
    try:
        service = DatabaseChatService()
        result = service.execute_query(
            session_id=request.session_id,
            query=request.query,
            user_id=current_user.id,
            max_rows=request.max_rows,
            explain_only=request.explain_only,
            safe_mode=request.safe_mode
        )
        
        logger.info(f"Query executed for user {current_user.id} in session {request.session_id}")
        return result
        
    except Exception as e:
        logger.error(f"Failed to execute query: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query execution failed: {str(e)}"
        )


@router.post("/natural-language", response_model=QueryResult)
async def process_natural_language_query(
    request: NaturalLanguageQueryRequest,
    current_user: User = Depends(get_current_user)
):
    """Process natural language query into SQL and execute."""
    try:
        service = DatabaseChatService()
        result = service.process_natural_language_query(
            session_id=request.session_id,
            natural_language=request.natural_language,
            user_id=current_user.id,
            context=request.context,
            max_rows=request.max_rows
        )
        
        logger.info(f"Natural language query processed for user {current_user.id}")
        return result
        
    except Exception as e:
        logger.error(f"Failed to process natural language query: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Natural language processing failed: {str(e)}"
        )


@router.get("/schema", response_model=List[DatabaseSchemaResponse])
async def get_database_schema(
    session_id: str,
    table_name: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """Get database schema information."""
    try:
        service = DatabaseChatService()
        schema_data = service.get_database_schema(
            session_id=session_id,
            user_id=current_user.id,
            table_name=table_name
        )
        
        # Return the schema data directly from the new schema manager
        return {
            "session_id": session_id,
            "database_type": schema_data.get("database_type", "unknown"),
            "tables": schema_data.get("tables", []),
            "relationships": schema_data.get("relationships", []),
            "total_tables": len(schema_data.get("tables", [])),
            "total_columns": sum(len(table.get("columns", [])) for table in schema_data.get("tables", [])),
            "introspected_at": schema_data.get("introspected_at")
        }
        
    except Exception as e:
        logger.error(f"Failed to get database schema: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve database schema: {str(e)}"
        )


@router.get("/sessions/{session_id}/queries", response_model=List[DatabaseQueryResponse])
async def get_session_queries(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all queries for a database session."""
    try:
        from app.modules.chat_database.models import DatabaseQuery
        
        queries = db.query(DatabaseQuery).filter(
            DatabaseQuery.session_id == session_id,
            DatabaseQuery.user_id == current_user.id
        ).order_by(DatabaseQuery.created_at.desc()).all()
        
        return [
            DatabaseQueryResponse(
                id=query.id,
                session_id=query.session_id,
                query_text=query.query_text,
                query_type=query.query_type,
                natural_language_query=query.natural_language_query,
                sql_query=query.sql_query,
                execution_time_ms=query.execution_time_ms,
                rows_affected=query.rows_affected,
                success=query.success,
                error_message=query.error_message,
                result_data=query.result_data,
                created_at=query.created_at
            )
            for query in queries
        ]
        
    except Exception as e:
        logger.error(f"Failed to get session queries: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve session queries"
        )


@router.get("/stats", response_model=DatabaseStatsResponse)
async def get_database_stats(
    current_user: User = Depends(get_current_user)
):
    """Get database chat statistics for the current user."""
    try:
        service = DatabaseChatService()
        stats = service.get_session_stats(current_user.id)
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get database stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve database statistics"
        )


@router.post("/sessions/{session_id}/extract-schema-manual")
async def extract_schema_manually(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Manually extract database schema using Ollama models."""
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
        
        # Initialize manual schema extractor
        extractor = ManualSchemaExtractor()
        
        # Prepare database information
        database_info = {
            'session_id': session_id,
            'database_type': session.database_type,
            'database_name': session.title,
            'extracted_at': datetime.utcnow().isoformat()
        }
        
        # Extract schema using Ollama
        schema_data = await extractor.extract_schema_with_ollama(session_id, database_info)
        
        if not schema_data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to extract schema using Ollama"
            )
        
        logger.info(f"Manual schema extraction completed for session {session_id}")
        return {
            "message": "Schema extracted successfully using Ollama",
            "session_id": session_id,
            "extraction_method": "ollama_manual",
            "schema_data": schema_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to extract schema manually: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Manual schema extraction failed: {str(e)}"
        )


@router.post("/sessions/{session_id}/extract-table-schema")
async def extract_table_schema_manually(
    session_id: str,
    table_name: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Manually extract schema for a specific table using Ollama."""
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
        
        # Initialize manual schema extractor
        extractor = ManualSchemaExtractor()
        
        # Get table structure (this would need to be provided or fetched)
        table_structure = {
            'table_name': table_name,
            'columns': [],  # This would be populated with actual column info
            'constraints': []
        }
        
        # Extract table schema using Ollama
        schema_data = await extractor.extract_table_schema(session_id, table_name, table_structure)
        
        if not schema_data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to extract table schema using Ollama"
            )
        
        logger.info(f"Table schema extraction completed for {table_name} in session {session_id}")
        return {
            "message": f"Table schema extracted successfully for {table_name}",
            "session_id": session_id,
            "table_name": table_name,
            "extraction_method": "ollama_manual",
            "schema_data": schema_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to extract table schema manually: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Table schema extraction failed: {str(e)}"
        )


@router.put("/sessions/{session_id}/tables/{table_name}/status")
async def update_table_status(
    session_id: str,
    table_name: str,
    is_active: bool,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update table activation status."""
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
        
        # Update table status in session metadata
        metadata = session.metadata or {}
        table_status = metadata.get("table_status", {})
        table_status[table_name] = is_active
        metadata["table_status"] = table_status
        
        session.metadata = metadata
        db.commit()
        
        logger.info(f"Table {table_name} status updated to {is_active} for session {session_id}")
        return {"message": f"Table {table_name} status updated successfully", "is_active": is_active}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update table status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update table status: {str(e)}"
        )


@router.put("/sessions/{session_id}/tables/{table_name}/columns/{column_name}/status")
async def update_column_status(
    session_id: str,
    table_name: str,
    column_name: str,
    is_active: bool,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update column activation status."""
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
        
        # Update column status in session metadata
        metadata = session.metadata or {}
        column_status = metadata.get("column_status", {})
        if table_name not in column_status:
            column_status[table_name] = {}
        column_status[table_name][column_name] = is_active
        metadata["column_status"] = column_status
        
        session.metadata = metadata
        db.commit()
        
        logger.info(f"Column {table_name}.{column_name} status updated to {is_active} for session {session_id}")
        return {"message": f"Column {column_name} status updated successfully", "is_active": is_active}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update column status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update column status: {str(e)}"
        )


@router.put("/sessions/{session_id}/tables/{table_name}/description")
async def update_table_description(
    session_id: str,
    table_name: str,
    description: str,
    business_purpose: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update table description."""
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
        
        # Update table description in session metadata
        metadata = session.metadata or {}
        table_descriptions = metadata.get("table_descriptions", {})
        table_descriptions[table_name] = {
            "description": description,
            "business_purpose": business_purpose or description,
            "updated_at": datetime.utcnow().isoformat()
        }
        metadata["table_descriptions"] = table_descriptions
        
        session.metadata = metadata
        db.commit()
        
        logger.info(f"Table {table_name} description updated for session {session_id}")
        return {"message": f"Table {table_name} description updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update table description: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update table description: {str(e)}"
        )


@router.put("/sessions/{session_id}/tables/{table_name}/columns/{column_name}/description")
async def update_column_description(
    session_id: str,
    table_name: str,
    column_name: str,
    description: str,
    business_purpose: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update column description."""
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
        
        # Update column description in session metadata
        metadata = session.metadata or {}
        column_descriptions = metadata.get("column_descriptions", {})
        if table_name not in column_descriptions:
            column_descriptions[table_name] = {}
        column_descriptions[table_name][column_name] = {
            "description": description,
            "business_purpose": business_purpose or description,
            "updated_at": datetime.utcnow().isoformat()
        }
        metadata["column_descriptions"] = column_descriptions
        
        session.metadata = metadata
        db.commit()
        
        logger.info(f"Column {table_name}.{column_name} description updated for session {session_id}")
        return {"message": f"Column {column_name} description updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update column description: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update column description: {str(e)}"
        )
