"""
Embedding Models - Pydantic Schemas
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime

from app.modules.embedding_models.models import EmbeddingModelType, EmbeddingModelStatus


class EmbeddingModelCreate(BaseModel):
    """Schema for creating an embedding model."""
    model_config = ConfigDict(protected_namespaces=())
    
    name: str = Field(..., min_length=1, max_length=255)
    display_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    model_type: EmbeddingModelType
    model_path: str = Field(..., min_length=1, max_length=500)
    dimensions: int = Field(..., ge=64, le=4096)
    max_sequence_length: int = Field(default=512, ge=128, le=32768)
    supported_languages: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    size_mb: Optional[int] = Field(None, ge=0)
    speed_rating: int = Field(default=3, ge=1, le=5)
    quality_rating: int = Field(default=3, ge=1, le=5)
    is_active: bool = Field(default=False)
    remote_api_url: Optional[str] = Field(None, max_length=500)
    remote_api_key: Optional[str] = Field(None, max_length=255)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    order_index: int = Field(default=0)


class EmbeddingModelUpdate(BaseModel):
    """Schema for updating an embedding model."""
    model_config = ConfigDict(protected_namespaces=())
    
    display_name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    is_active: Optional[bool] = None
    status: Optional[EmbeddingModelStatus] = None
    remote_api_url: Optional[str] = Field(None, max_length=500)
    remote_api_key: Optional[str] = Field(None, max_length=255)
    parameters: Optional[Dict[str, Any]] = None
    order_index: Optional[int] = None


class EmbeddingModelResponse(BaseModel):
    """Embedding model response schema."""
    model_config = ConfigDict(protected_namespaces=())
    
    id: str
    name: str
    display_name: str
    description: Optional[str]
    model_type: EmbeddingModelType
    model_path: str
    dimensions: int
    max_sequence_length: int
    supported_languages: List[str]
    strengths: List[str]
    size_mb: Optional[int]
    speed_rating: int
    quality_rating: int
    status: EmbeddingModelStatus
    is_active: bool
    is_default: bool
    remote_api_url: Optional[str]
    parameters: Dict[str, Any]
    extra_metadata: Dict[str, Any]
    order_index: int
    created_at: str
    updated_at: str
    
    model_config = ConfigDict(from_attributes=True)


class EmbeddingModelTestRequest(BaseModel):
    """Schema for testing an embedding model."""
    model_config = ConfigDict(protected_namespaces=())
    
    text: str = Field(..., min_length=1, max_length=1000)


class EmbeddingModelTestResponse(BaseModel):
    """Response from testing an embedding model."""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool
    model_id: str
    model_name: str
    dimensions: int
    embedding_sample: List[float] = Field(default_factory=list)  # First 10 dimensions
    processing_time_ms: float
    message: Optional[str] = None


class RecommendedEmbeddingModel(BaseModel):
    """Recommended embedding model (not yet installed)."""
    model_config = ConfigDict(protected_namespaces=())
    
    name: str
    display_name: str
    description: str
    model_type: EmbeddingModelType
    model_path: str
    dimensions: int
    max_sequence_length: int
    supported_languages: List[str]
    strengths: List[str]
    size_mb: int
    speed_rating: int
    quality_rating: int
    recommended_for: List[str]  # ['arabic', 'multilingual', 'long_documents', etc.]
    is_installed: bool = False

