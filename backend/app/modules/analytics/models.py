"""
Analytics Module - Database Models
"""
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Integer, Float, JSON, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class QueryAnalytics(Base):
    """Query analytics tracking."""
    
    __tablename__ = "query_analytics"
    
    id = Column(String(36), primary_key=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    knowledge_base_id = Column(String(36), ForeignKey("knowledge_bases.id", ondelete="CASCADE"), nullable=True, index=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=True)
    
    # Query details
    query_text = Column(Text, nullable=False)
    query_type = Column(String(50), nullable=False)  # chat, search, analysis
    language = Column(String(10), nullable=False)
    
    # Performance metrics
    response_time_ms = Column(Integer, nullable=False)
    tokens_used = Column(Integer, nullable=True)
    chunks_retrieved = Column(Integer, nullable=True)
    
    # Quality metrics
    relevance_score = Column(Float, nullable=True)
    user_feedback = Column(Integer, nullable=True)  # 1-5 rating
    
    # Results
    results_count = Column(Integer, nullable=True)
    extra_metadata = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    user = relationship("User")
    knowledge_base = relationship("KnowledgeBase")
    conversation = relationship("Conversation")
    
    def __repr__(self):
        return f"<QueryAnalytics {self.id}>"


class UsageStatistics(Base):
    """Daily usage statistics."""
    
    __tablename__ = "usage_statistics"
    
    id = Column(String(36), primary_key=True, index=True)
    date = Column(DateTime, nullable=False, index=True)
    
    # User stats
    total_users = Column(Integer, default=0)
    active_users = Column(Integer, default=0)
    new_users = Column(Integer, default=0)
    
    # Knowledge base stats
    total_knowledge_bases = Column(Integer, default=0)
    new_knowledge_bases = Column(Integer, default=0)
    total_documents = Column(Integer, default=0)
    new_documents = Column(Integer, default=0)
    
    # Activity stats
    total_queries = Column(Integer, default=0)
    total_conversations = Column(Integer, default=0)
    total_messages = Column(Integer, default=0)
    
    # Performance stats
    avg_response_time_ms = Column(Float, nullable=True)
    avg_relevance_score = Column(Float, nullable=True)
    
    # Storage stats
    total_storage_bytes = Column(Integer, default=0)
    
    extra_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<UsageStatistics {self.date}>"


class PerformanceMetrics(Base):
    """Real-time performance metrics."""
    
    __tablename__ = "performance_metrics"
    
    id = Column(String(36), primary_key=True, index=True)
    metric_type = Column(String(50), nullable=False, index=True)  # cpu, memory, query_time, etc.
    metric_name = Column(String(100), nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=True)
    extra_metadata = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def __repr__(self):
        return f"<PerformanceMetrics {self.metric_name}>"

