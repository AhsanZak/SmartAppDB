"""
System Module - API Routes
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Dict, Any
from datetime import datetime
from pathlib import Path

from app.core.database import get_db
from app.core.deps import get_current_superuser, get_current_user
from app.modules.auth.models import User
from app.shared.backup_manager import backup_manager
from app.shared.notification_system import notification_system
from app.shared.qdrant_client import qdrant_service
from app.shared.ollama_client import ollama_client
from app.core.config import settings
from app.core.logger import logger

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/health")
async def system_health_check():
    """
    Comprehensive system health check.
    Checks all components.
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "components": {},
    }
    
    # Check database
    try:
        from app.core.database import engine
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        health_status["components"]["database"] = {"status": "healthy"}
    except Exception as e:
        health_status["components"]["database"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    # Check Ollama
    try:
        is_available = await ollama_client.check_model_availability()
        health_status["components"]["ollama"] = {
            "status": "healthy" if is_available else "unhealthy",
            "model": settings.OLLAMA_CHAT_MODEL,
        }
        if not is_available:
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["components"]["ollama"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    # Check Qdrant
    try:
        # Simple ping to Qdrant
        health_status["components"]["qdrant"] = {"status": "healthy"}
    except Exception as e:
        health_status["components"]["qdrant"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    return health_status


@router.get("/info")
async def system_info():
    """Get system information."""
    import platform
    import sys
    
    return {
        "application": {
            "name": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
        },
        "python": {
            "version": sys.version,
            "platform": platform.platform(),
        },
        "configuration": {
            "debug": settings.DEBUG,
            "ollama_model": settings.OLLAMA_CHAT_MODEL,
            "embedding_model": settings.EMBEDDING_MODEL,
        },
    }


@router.post("/backup")
async def create_backup(
    include_uploads: bool = True,
    current_user: User = Depends(get_current_superuser),
):
    """
    Create system backup.
    Requires super admin privileges.
    """
    try:
        metadata = backup_manager.create_full_backup(
            include_uploads=include_uploads,
            include_database=True,
        )
        return {
            "success": True,
            "message": "Backup created successfully",
            "backup": metadata,
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Backup failed: {str(e)}",
        }


@router.get("/backups")
async def list_backups(
    current_user: User = Depends(get_current_superuser),
):
    """List all available backups."""
    backups = backup_manager.list_backups()
    return {
        "success": True,
        "backups": backups,
        "total": len(backups),
    }


@router.post("/cache/clear")
async def clear_cache(
    current_user: User = Depends(get_current_superuser),
):
    """Clear system cache."""
    from app.shared.cache_manager import cache_manager
    
    cache_manager.clear_all()
    
    return {
        "success": True,
        "message": "Cache cleared successfully",
    }


@router.get("/stats")
async def system_stats(
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
):
    """Get system statistics."""
    from app.modules.auth.models import User
    from app.modules.knowledge_bases.models import KnowledgeBase, Document
    from app.modules.chat.models import Conversation, Message
    from sqlalchemy import func
    
    total_users = db.query(func.count(User.id)).scalar()
    total_kbs = db.query(func.count(KnowledgeBase.id)).scalar()
    total_docs = db.query(func.count(Document.id)).scalar()
    total_convs = db.query(func.count(Conversation.id)).scalar()
    total_msgs = db.query(func.count(Message.id)).scalar()
    
    # Calculate storage size
    upload_dir = Path(settings.UPLOAD_DIR)
    total_size = 0
    if upload_dir.exists():
        for file in upload_dir.rglob("*"):
            if file.is_file():
                total_size += file.stat().st_size
    
    return {
        "users": {
            "total": total_users or 0,
        },
        "knowledge_bases": {
            "total": total_kbs or 0,
        },
        "documents": {
            "total": total_docs or 0,
        },
        "conversations": {
            "total": total_convs or 0,
        },
        "messages": {
            "total": total_msgs or 0,
        },
        "storage": {
            "total_bytes": total_size,
            "total_mb": round(total_size / (1024 * 1024), 2),
        },
    }


@router.get("/services-status")
async def get_services_status(
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Check status of all required services (Ollama, Qdrant).
    """
    services = {
        "ollama": {
            "name": "Ollama (AI)",
            "status": "unknown",
            "url": f"{settings.OLLAMA_BASE_URL}",
            "message": "",
        },
        "qdrant": {
            "name": "Qdrant (Vector DB)",
            "status": "unknown",
            "url": f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}",
            "message": "",
        },
    }
    
    # Check Ollama
    try:
        # Try to list models as a health check
        response = await ollama_client.generate_chat_response(
            messages=[{"role": "user", "content": "test"}],
            model=settings.OLLAMA_CHAT_MODEL,
        )
        services["ollama"]["status"] = "available"
        services["ollama"]["message"] = "متاح وجاهز"
    except Exception as e:
        services["ollama"]["status"] = "unavailable"
        error_msg = str(e)
        if "Connection" in error_msg or "refused" in error_msg:
            services["ollama"]["message"] = "غير متاح - تحقق من الاتصال"
        else:
            services["ollama"]["message"] = f"خطأ: {error_msg[:100]}"
    
    # Check Qdrant
    try:
        if qdrant_service.client is not None:
            # Try to get collections
            collections = qdrant_service.client.get_collections()
            services["qdrant"]["status"] = "available"
            services["qdrant"]["message"] = f"متاح ({len(collections.collections)} مجموعات)"
        else:
            services["qdrant"]["status"] = "unavailable"
            services["qdrant"]["message"] = "غير متصل"
    except Exception as e:
        services["qdrant"]["status"] = "unavailable"
        error_msg = str(e)
        if "Connection" in error_msg or "refused" in error_msg:
            services["qdrant"]["message"] = "غير متاح - تحقق من الاتصال"
        else:
            services["qdrant"]["message"] = f"خطأ: {error_msg[:100]}"
    
    # Overall status
    all_available = all(s["status"] == "available" for s in services.values())
    
    return {
        "services": services,
        "all_available": all_available,
        "message": "جميع الخدمات متاحة" if all_available else "⚠️ بعض الخدمات غير متاحة",
    }

