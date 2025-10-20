"""
Analytics Module - API Routes
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.deps import get_current_active_user
from app.modules.auth.models import User
from app.modules.analytics.schemas import (
    AnalyticsDashboard,
    QueryInsights,
    QueryAnalyticsResponse,
)
from app.modules.analytics.service import analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=AnalyticsDashboard)
async def get_analytics_dashboard(
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get complete analytics dashboard.
    
    - **days**: Number of days to include (1-365)
    """
    return await analytics_service.get_dashboard(
        db=db,
        user_id=current_user.id,
        days=days,
    )


@router.get("/insights", response_model=QueryInsights)
async def get_query_insights(
    kb_id: Optional[str] = None,
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get advanced query insights with charts.
    
    - **kb_id**: Optional knowledge base ID to filter
    - **days**: Number of days to include
    """
    return await analytics_service.get_query_insights(
        db=db,
        user_id=current_user.id,
        kb_id=kb_id,
        days=days,
    )


@router.get("/performance")
async def get_performance_metrics(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Get real-time performance metrics."""
    from datetime import datetime, timedelta
    
    start_date = datetime.utcnow() - timedelta(days=7)
    metrics = await analytics_service._get_performance_metrics(
        db, current_user.id, start_date
    )
    
    return {
        "success": True,
        "metrics": metrics,
    }


@router.get("/export")
async def export_analytics(
    format: str = Query(default="json", regex="^(json|csv)$"),
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Export analytics data.
    
    - **format**: Export format (json or csv)
    - **days**: Number of days to include
    """
    dashboard = await analytics_service.get_dashboard(
        db=db,
        user_id=current_user.id,
        days=days,
    )
    
    if format == "json":
        return dashboard
    else:
        # Convert to CSV (simplified)
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["metric", "value"])
        writer.writeheader()
        
        for key, value in dashboard.overview.items():
            writer.writerow({"metric": key, "value": value})
        
        return {
            "success": True,
            "data": output.getvalue(),
        }

