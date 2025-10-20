"""
Analytics Module - Pydantic Schemas
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class QueryAnalyticsCreate(BaseModel):
    """Schema for creating query analytics."""
    query_text: str
    query_type: str
    language: str
    response_time_ms: int
    tokens_used: Optional[int] = None
    chunks_retrieved: Optional[int] = None
    relevance_score: Optional[float] = None
    results_count: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class QueryAnalyticsResponse(BaseModel):
    """Query analytics response."""
    id: str
    user_id: str
    query_text: str
    query_type: str
    language: str
    response_time_ms: int
    chunks_retrieved: Optional[int] = None
    relevance_score: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class UsageStatsResponse(BaseModel):
    """Usage statistics response."""
    date: datetime
    total_users: int = 0
    active_users: int = 0
    new_users: int = 0
    total_knowledge_bases: int = 0
    total_documents: int = 0
    total_queries: int = 0
    total_conversations: int = 0
    avg_response_time_ms: Optional[float] = None
    avg_relevance_score: Optional[float] = None
    
    class Config:
        from_attributes = True


class AnalyticsDashboard(BaseModel):
    """Complete analytics dashboard data."""
    overview: Dict[str, Any]
    usage_trends: List[UsageStatsResponse]
    top_queries: List[QueryAnalyticsResponse]
    performance_metrics: Dict[str, Any]
    knowledge_base_stats: List[Dict[str, Any]]


class ChartData(BaseModel):
    """Chart data for visualization."""
    chart_type: str  # line, bar, pie, area
    labels: List[str]
    datasets: List[Dict[str, Any]]
    options: Optional[Dict[str, Any]] = None


class QueryInsights(BaseModel):
    """Advanced query insights."""
    total_queries: int
    avg_response_time: float
    success_rate: float
    popular_topics: List[Dict[str, Any]]
    time_distribution: ChartData
    language_distribution: ChartData
    performance_trend: ChartData

