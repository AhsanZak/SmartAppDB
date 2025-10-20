"""
Knowledge Bases Module - Pydantic Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from app.modules.knowledge_bases.models import KnowledgeBaseStatus, DocumentStatus


class KnowledgeBaseCreate(BaseModel):
    """Schema for creating a knowledge base."""
    name: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    language: str = Field(default="ar", pattern="^(ar|en|both)$")
    settings: Optional[Dict[str, Any]] = None


class KnowledgeBaseUpdate(BaseModel):
    """Schema for updating a knowledge base."""
    name: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = None
    language: Optional[str] = Field(None, pattern="^(ar|en|both)$")
    status: Optional[KnowledgeBaseStatus] = None
    settings: Optional[Dict[str, Any]] = None


class KnowledgeBaseResponse(BaseModel):
    """Knowledge base response schema."""
    id: str
    name: str
    description: Optional[str] = None
    user_id: str
    language: str
    status: KnowledgeBaseStatus
    settings: Optional[Dict[str, Any]] = None
    extra_metadata: Optional[Dict[str, Any]] = None
    document_count: int = 0
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class DocumentUploadResponse(BaseModel):
    """Document upload response."""
    id: str
    file_name: str
    original_name: str
    file_type: str
    file_size: int
    status: DocumentStatus
    created_at: datetime


class DocumentResponse(BaseModel):
    """Document response schema."""
    id: str
    knowledge_base_id: str
    file_name: str
    original_name: str
    file_type: str
    file_size: int
    status: DocumentStatus
    processing_error: Optional[str] = None
    chunks: int = 0
    extra_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class KnowledgeBaseWithDocuments(KnowledgeBaseResponse):
    """Knowledge base with documents."""
    documents: List[DocumentResponse] = []

