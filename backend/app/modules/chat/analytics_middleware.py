"""
Analytics Middleware for Automatic Tracking
"""
import time
from typing import Optional
from sqlalchemy.orm import Session

from app.modules.analytics.models import QueryAnalytics
from app.modules.analytics.schemas import QueryAnalyticsCreate
from app.modules.analytics.service import analytics_service
from app.core.logger import logger


class ChatAnalyticsTracker:
    """Automatic tracking for chat queries."""
    
    @staticmethod
    async def track_chat_query(
        db: Session,
        user_id: str,
        kb_id: str,
        conversation_id: Optional[str],
        query: str,
        language: str,
        start_time: float,
        chunks_retrieved: int,
        relevance_score: Optional[float] = None,
    ) -> None:
        """
        Track chat query analytics automatically.
        
        Args:
            db: Database session
            user_id: User ID
            kb_id: Knowledge base ID
            conversation_id: Conversation ID
            query: Query text
            language: Query language
            start_time: Query start time
            chunks_retrieved: Number of chunks retrieved
            relevance_score: Optional relevance score
        """
        try:
            response_time_ms = int((time.time() - start_time) * 1000)
            
            analytics_data = QueryAnalyticsCreate(
                query_text=query[:500],  # Limit length
                query_type="chat",
                language=language,
                response_time_ms=response_time_ms,
                chunks_retrieved=chunks_retrieved,
                relevance_score=relevance_score,
                results_count=chunks_retrieved,
            )
            
            await analytics_service.track_query(
                db=db,
                user_id=user_id,
                kb_id=kb_id,
                conversation_id=conversation_id,
                analytics_data=analytics_data,
            )
            
        except Exception as e:
            logger.error(f"Failed to track analytics: {e}")
            # Don't fail the main operation


# Global instance
chat_analytics_tracker = ChatAnalyticsTracker()

