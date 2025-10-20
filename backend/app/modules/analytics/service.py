"""
Analytics Module - Business Logic Service
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timedelta
import uuid

from app.modules.analytics.models import QueryAnalytics, UsageStatistics, PerformanceMetrics
from app.modules.analytics.schemas import (
    QueryAnalyticsCreate,
    AnalyticsDashboard,
    ChartData,
    QueryInsights,
)
from app.modules.auth.models import User
from app.modules.knowledge_bases.models import KnowledgeBase, Document
from app.modules.chat.models import Conversation, Message
from app.core.logger import logger


class AnalyticsService:
    """Service for analytics and reporting."""
    
    @staticmethod
    async def track_query(
        db: Session,
        user_id: str,
        kb_id: Optional[str],
        conversation_id: Optional[str],
        analytics_data: QueryAnalyticsCreate,
    ) -> QueryAnalytics:
        """Track a query for analytics."""
        analytics = QueryAnalytics(
            id=str(uuid.uuid4()),
            user_id=user_id,
            knowledge_base_id=kb_id,
            conversation_id=conversation_id,
            **analytics_data.model_dump(),
        )
        
        db.add(analytics)
        db.commit()
        db.refresh(analytics)
        
        logger.debug(f"Tracked query analytics: {analytics.id}")
        return analytics
    
    @staticmethod
    async def get_dashboard(
        db: Session,
        user_id: str,
        days: int = 30,
    ) -> AnalyticsDashboard:
        """Get complete analytics dashboard."""
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Overview stats
        overview = await AnalyticsService._get_overview_stats(db, user_id)
        
        # Usage trends
        usage_trends = await AnalyticsService._get_usage_trends(db, user_id, days)
        
        # Top queries
        top_queries = db.query(QueryAnalytics).filter(
            QueryAnalytics.user_id == user_id,
            QueryAnalytics.created_at >= start_date,
        ).order_by(desc(QueryAnalytics.created_at)).limit(10).all()
        
        # Performance metrics
        perf_metrics = await AnalyticsService._get_performance_metrics(db, user_id, start_date)
        
        # Knowledge base stats
        kb_stats = await AnalyticsService._get_kb_stats(db, user_id)
        
        return AnalyticsDashboard(
            overview=overview,
            usage_trends=usage_trends,
            top_queries=top_queries,
            performance_metrics=perf_metrics,
            knowledge_base_stats=kb_stats,
        )
    
    @staticmethod
    async def get_query_insights(
        db: Session,
        user_id: str,
        kb_id: Optional[str] = None,
        days: int = 30,
    ) -> QueryInsights:
        """Get advanced query insights with charts."""
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Base query
        query = db.query(QueryAnalytics).filter(
            QueryAnalytics.user_id == user_id,
            QueryAnalytics.created_at >= start_date,
        )
        
        if kb_id:
            query = query.filter(QueryAnalytics.knowledge_base_id == kb_id)
        
        queries = query.all()
        
        if not queries:
            return QueryInsights(
                total_queries=0,
                avg_response_time=0,
                success_rate=0,
                popular_topics=[],
                time_distribution=ChartData(chart_type="line", labels=[], datasets=[]),
                language_distribution=ChartData(chart_type="pie", labels=[], datasets=[]),
                performance_trend=ChartData(chart_type="area", labels=[], datasets=[]),
            )
        
        # Calculate metrics
        total_queries = len(queries)
        avg_response_time = sum(q.response_time_ms for q in queries) / total_queries
        success_rate = sum(1 for q in queries if q.relevance_score and q.relevance_score > 0.7) / total_queries * 100
        
        # Popular topics (simplified - extract common words)
        popular_topics = await AnalyticsService._extract_popular_topics(queries)
        
        # Time distribution
        time_dist = await AnalyticsService._get_time_distribution(queries)
        
        # Language distribution
        lang_dist = await AnalyticsService._get_language_distribution(queries)
        
        # Performance trend
        perf_trend = await AnalyticsService._get_performance_trend(queries)
        
        return QueryInsights(
            total_queries=total_queries,
            avg_response_time=avg_response_time,
            success_rate=success_rate,
            popular_topics=popular_topics,
            time_distribution=time_dist,
            language_distribution=lang_dist,
            performance_trend=perf_trend,
        )
    
    @staticmethod
    async def _get_overview_stats(db: Session, user_id: str) -> Dict[str, Any]:
        """Get overview statistics."""
        total_kbs = db.query(func.count(KnowledgeBase.id)).filter(
            KnowledgeBase.user_id == user_id
        ).scalar()
        
        total_docs = db.query(func.count(Document.id)).join(KnowledgeBase).filter(
            KnowledgeBase.user_id == user_id
        ).scalar()
        
        total_convs = db.query(func.count(Conversation.id)).filter(
            Conversation.user_id == user_id
        ).scalar()
        
        total_queries = db.query(func.count(QueryAnalytics.id)).filter(
            QueryAnalytics.user_id == user_id
        ).scalar()
        
        avg_response_time = db.query(func.avg(QueryAnalytics.response_time_ms)).filter(
            QueryAnalytics.user_id == user_id
        ).scalar() or 0
        
        return {
            "total_knowledge_bases": total_kbs or 0,
            "total_documents": total_docs or 0,
            "total_conversations": total_convs or 0,
            "total_queries": total_queries or 0,
            "avg_response_time_ms": round(avg_response_time, 2),
        }
    
    @staticmethod
    async def _get_usage_trends(db: Session, user_id: str, days: int) -> List[Dict[str, Any]]:
        """Get usage trends over time."""
        trends = []
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=i)
            start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = start_of_day + timedelta(days=1)
            
            queries_count = db.query(func.count(QueryAnalytics.id)).filter(
                QueryAnalytics.user_id == user_id,
                QueryAnalytics.created_at >= start_of_day,
                QueryAnalytics.created_at < end_of_day,
            ).scalar() or 0
            
            trends.append({
                "date": start_of_day,
                "total_users": 1,
                "active_users": 1 if queries_count > 0 else 0,
                "new_users": 0,
                "total_knowledge_bases": 0,
                "total_documents": 0,
                "total_queries": queries_count,
                "total_conversations": 0,
                "avg_response_time_ms": None,
                "avg_relevance_score": None,
            })
        
        return list(reversed(trends))
    
    @staticmethod
    async def _get_performance_metrics(db: Session, user_id: str, start_date: datetime) -> Dict[str, Any]:
        """Get performance metrics."""
        queries = db.query(QueryAnalytics).filter(
            QueryAnalytics.user_id == user_id,
            QueryAnalytics.created_at >= start_date,
        ).all()
        
        if not queries:
            return {
                "avg_response_time": 0,
                "min_response_time": 0,
                "max_response_time": 0,
                "p95_response_time": 0,
            }
        
        response_times = sorted([q.response_time_ms for q in queries])
        
        return {
            "avg_response_time": sum(response_times) / len(response_times),
            "min_response_time": min(response_times),
            "max_response_time": max(response_times),
            "p95_response_time": response_times[int(len(response_times) * 0.95)] if response_times else 0,
        }
    
    @staticmethod
    async def _get_kb_stats(db: Session, user_id: str) -> List[Dict[str, Any]]:
        """Get knowledge base statistics."""
        kbs = db.query(KnowledgeBase).filter(KnowledgeBase.user_id == user_id).all()
        
        stats = []
        for kb in kbs:
            doc_count = len(kb.documents)
            conv_count = len(kb.conversations)
            
            query_count = db.query(func.count(QueryAnalytics.id)).filter(
                QueryAnalytics.knowledge_base_id == kb.id
            ).scalar()
            
            stats.append({
                "id": kb.id,
                "name": kb.name,
                "documents": doc_count,
                "conversations": conv_count,
                "queries": query_count or 0,
            })
        
        return stats
    
    @staticmethod
    async def _extract_popular_topics(queries: List[QueryAnalytics]) -> List[Dict[str, Any]]:
        """Extract popular topics from queries."""
        from collections import Counter
        
        # Simple word frequency (can be enhanced with NLP)
        all_words = []
        for q in queries:
            words = q.query_text.lower().split()
            # Filter out common words
            words = [w for w in words if len(w) > 3 and w not in ['what', 'how', 'when', 'where', 'why', 'which', 'ماذا', 'كيف', 'متى', 'أين', 'لماذا']]
            all_words.extend(words)
        
        word_counts = Counter(all_words)
        top_words = word_counts.most_common(10)
        
        return [{"topic": word, "count": count} for word, count in top_words]
    
    @staticmethod
    async def _get_time_distribution(queries: List[QueryAnalytics]) -> ChartData:
        """Get time distribution chart data."""
        from collections import defaultdict
        
        hourly_counts = defaultdict(int)
        for q in queries:
            hour = q.created_at.hour
            hourly_counts[hour] += 1
        
        labels = [f"{h:02d}:00" for h in range(24)]
        data = [hourly_counts.get(h, 0) for h in range(24)]
        
        return ChartData(
            chart_type="line",
            labels=labels,
            datasets=[{
                "label": "Queries per Hour",
                "data": data,
                "borderColor": "rgb(59, 130, 246)",
                "backgroundColor": "rgba(59, 130, 246, 0.1)",
            }],
        )
    
    @staticmethod
    async def _get_language_distribution(queries: List[QueryAnalytics]) -> ChartData:
        """Get language distribution chart data."""
        from collections import Counter
        
        lang_counts = Counter(q.language for q in queries)
        
        return ChartData(
            chart_type="pie",
            labels=list(lang_counts.keys()),
            datasets=[{
                "data": list(lang_counts.values()),
                "backgroundColor": [
                    "rgb(59, 130, 246)",
                    "rgb(16, 185, 129)",
                    "rgb(249, 115, 22)",
                ],
            }],
        )
    
    @staticmethod
    async def _get_performance_trend(queries: List[QueryAnalytics]) -> ChartData:
        """Get performance trend chart data."""
        from collections import defaultdict
        
        daily_times = defaultdict(list)
        for q in queries:
            date_key = q.created_at.strftime("%Y-%m-%d")
            daily_times[date_key].append(q.response_time_ms)
        
        sorted_dates = sorted(daily_times.keys())
        labels = sorted_dates
        avg_times = [sum(daily_times[date]) / len(daily_times[date]) for date in sorted_dates]
        
        return ChartData(
            chart_type="area",
            labels=labels,
            datasets=[{
                "label": "Avg Response Time (ms)",
                "data": avg_times,
                "borderColor": "rgb(139, 92, 246)",
                "backgroundColor": "rgba(139, 92, 246, 0.2)",
                "fill": True,
            }],
        )


# Global instance
analytics_service = AnalyticsService()

