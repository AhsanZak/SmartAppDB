"""
Knowledge Bases Module - Database Models
"""
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Enum as SQLEnum, Integer, Text, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


class KnowledgeBaseStatus(str, enum.Enum):
    """Knowledge base status enumeration."""
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"
    PROCESSING = "PROCESSING"


class DocumentStatus(str, enum.Enum):
    """Document status enumeration."""
    UPLOADING = "UPLOADING"
    PROCESSING = "PROCESSING"
    READY = "READY"
    FAILED = "FAILED"
    DELETED = "DELETED"


class KnowledgeBase(Base):
    """Knowledge base model."""
    
    __tablename__ = "knowledge_bases"
    __table_args__ = (
        UniqueConstraint('user_id', 'name', name='uq_user_kb_name'),
    )
    
    id = Column(String(36), primary_key=True, index=True)
    name = Column(String(191), nullable=False)  # 191 for MySQL UTF-8 key limit
    description = Column(Text, nullable=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    language = Column(String(10), default="ar", nullable=False)
    status = Column(SQLEnum(KnowledgeBaseStatus), default=KnowledgeBaseStatus.ACTIVE, nullable=False)
    settings = Column(JSON, nullable=True)
    extra_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="knowledge_bases")
    documents = relationship("Document", back_populates="knowledge_base", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="knowledge_base", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<KnowledgeBase {self.name}>"


class Document(Base):
    """Document model."""
    
    __tablename__ = "documents"
    
    id = Column(String(36), primary_key=True, index=True)
    knowledge_base_id = Column(String(36), ForeignKey("knowledge_bases.id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(Integer, nullable=False)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.UPLOADING, nullable=False)
    processing_error = Column(Text, nullable=True)
    chunks = Column(Integer, default=0, nullable=False)
    vector_ids = Column(JSON, nullable=True)
    extra_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationship
    knowledge_base = relationship("KnowledgeBase", back_populates="documents")
    
    def __repr__(self):
        return f"<Document {self.original_name}>"

