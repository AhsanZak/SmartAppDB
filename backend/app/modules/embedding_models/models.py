"""
Embedding Models - Database Models
"""
from sqlalchemy import Column, String, Integer, Boolean, JSON, Enum as SQLEnum
from sqlalchemy.sql import func
import enum
import uuid

from app.core.database import Base


class EmbeddingModelType(str, enum.Enum):
    """Types of embedding models."""
    MULTILINGUAL = "multilingual"
    ARABIC_SPECIALIZED = "arabic_specialized"
    CHINESE_SPECIALIZED = "chinese_specialized"
    LONG_CONTEXT = "long_context"
    FAST = "fast"
    CUSTOM = "custom"


class EmbeddingModelStatus(str, enum.Enum):
    """Status of embedding model."""
    AVAILABLE = "available"  # Can be downloaded
    DOWNLOADING = "downloading"
    READY = "ready"  # Downloaded and ready to use
    FAILED = "failed"
    DISABLED = "disabled"


class EmbeddingModel(Base):
    """Embedding model configuration."""
    __tablename__ = "embedding_models"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Basic info
    name = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=False)
    description = Column(String(1000))
    
    # Model details
    model_type = Column(SQLEnum(EmbeddingModelType), nullable=False)
    model_path = Column(String(500), nullable=False)  # HuggingFace model path or 'remote'
    dimensions = Column(Integer, nullable=False)
    max_sequence_length = Column(Integer, default=512)
    
    # Capabilities
    supported_languages = Column(JSON, default=list)  # ['ar', 'en', 'zh', ...]
    strengths = Column(JSON, default=list)  # ['general', 'legal', 'medical', ...]
    
    # Performance metrics
    size_mb = Column(Integer)  # Model size in MB
    speed_rating = Column(Integer, default=3)  # 1-5 stars
    quality_rating = Column(Integer, default=3)  # 1-5 stars
    
    # Status
    status = Column(SQLEnum(EmbeddingModelStatus), default=EmbeddingModelStatus.AVAILABLE)
    is_active = Column(Boolean, default=False)
    is_default = Column(Boolean, default=False)
    
    # Remote API (optional)
    remote_api_url = Column(String(500), nullable=True)
    remote_api_key = Column(String(255), nullable=True)
    
    # Metadata
    parameters = Column(JSON, default=dict)
    extra_metadata = Column(JSON, default=dict)
    
    # Order for display
    order_index = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(String(50), default=lambda: func.now())
    updated_at = Column(String(50), default=lambda: func.now(), onupdate=lambda: func.now())
    
    def __repr__(self):
        return f"<EmbeddingModel {self.display_name}>"

