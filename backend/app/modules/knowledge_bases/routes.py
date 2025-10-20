"""
Knowledge Bases Module - API Routes with Advanced Features
"""
from fastapi import APIRouter, Depends, File, UploadFile, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.core.deps import get_current_active_user
from app.modules.auth.models import User
from app.modules.knowledge_bases.schemas import (
    KnowledgeBaseCreate,
    KnowledgeBaseUpdate,
    KnowledgeBaseResponse,
    DocumentUploadResponse,
    DocumentResponse,
    KnowledgeBaseWithDocuments,
)
from app.modules.knowledge_bases.service import kb_service
from app.modules.knowledge_bases.semantic_search import semantic_search

router = APIRouter(prefix="/knowledge-bases", tags=["Knowledge Bases"])


@router.post("/", response_model=KnowledgeBaseResponse)
async def create_knowledge_base(
    kb_data: KnowledgeBaseCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Create a new knowledge base."""
    return await kb_service.create_knowledge_base(
        db=db,
        kb_data=kb_data,
        user_id=current_user.id,
    )


@router.get("/", response_model=List[KnowledgeBaseResponse])
async def list_knowledge_bases(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """List all knowledge bases for current user."""
    return await kb_service.list_knowledge_bases(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )


@router.get("/{kb_id}", response_model=KnowledgeBaseWithDocuments)
async def get_knowledge_base(
    kb_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Get a knowledge base by ID with its documents."""
    return await kb_service.get_knowledge_base(
        db=db,
        kb_id=kb_id,
        user_id=current_user.id,
    )


@router.put("/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: str,
    kb_data: KnowledgeBaseUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Update a knowledge base."""
    return await kb_service.update_knowledge_base(
        db=db,
        kb_id=kb_id,
        kb_data=kb_data,
        user_id=current_user.id,
    )


@router.delete("/{kb_id}")
async def delete_knowledge_base(
    kb_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Delete a knowledge base and all its data."""
    await kb_service.delete_knowledge_base(
        db=db,
        kb_id=kb_id,
        user_id=current_user.id,
    )
    return {"message": "Knowledge base deleted successfully"}


@router.post("/{kb_id}/documents", response_model=DocumentUploadResponse)
async def upload_document(
    kb_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Upload a document to a knowledge base."""
    return await kb_service.upload_document(
        db=db,
        kb_id=kb_id,
        user_id=current_user.id,
        file=file,
    )


@router.get("/{kb_id}/documents", response_model=List[DocumentResponse])
async def list_documents(
    kb_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """List all documents in a knowledge base."""
    kb = await kb_service.get_knowledge_base(
        db=db,
        kb_id=kb_id,
        user_id=current_user.id,
    )
    return kb.documents


@router.post("/documents/{doc_id}/retry")
async def retry_document(
    doc_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Retry processing a failed document."""
    await kb_service.retry_document_processing(
        db=db,
        document_id=doc_id,
        user_id=current_user.id,
    )
    return {"message": "تم بدء إعادة معالجة المستند"}


@router.post("/{kb_id}/rebuild")
async def rebuild_collection(
    kb_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Rebuild Qdrant collection from existing documents."""
    result = await kb_service.rebuild_collection(
        db=db,
        kb_id=kb_id,
        user_id=current_user.id,
    )
    return result


@router.delete("/documents/{doc_id}")
async def delete_document(
    doc_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Delete a document from a knowledge base."""
    await kb_service.delete_document(
        db=db,
        doc_id=doc_id,
        user_id=current_user.id,
    )
    return {"message": "Document deleted successfully"}


@router.post("/{kb_id}/search")
async def semantic_search_endpoint(
    kb_id: str,
    query: str = Query(..., min_length=1),
    search_type: str = Query(default="hybrid", regex="^(semantic|hybrid|keyword)$"),
    top_k: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Advanced semantic search in knowledge base.
    
    - **query**: Search query
    - **search_type**: semantic, hybrid, or keyword
    - **top_k**: Number of results
    """
    # Verify KB access
    await kb_service.get_knowledge_base(db, kb_id, current_user.id)
    
    if search_type == "hybrid":
        results = await semantic_search.hybrid_search(
            kb_id=kb_id,
            query=query,
            top_k=top_k,
        )
    else:
        results = await rag_service.search_relevant_chunks(
            kb_id=kb_id,
            query=query,
            top_k=top_k,
        )
    
    return {
        "success": True,
        "query": query,
        "results": results,
        "total": len(results),
    }
