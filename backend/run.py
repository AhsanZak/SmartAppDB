"""
Backend Server Startup Script
Run this file to start the backend server
"""
import uvicorn
from app.core.config import settings
from app.core.logger import logger

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("🚀 Starting SmartMijharrDB Backend Server")
    logger.info("=" * 60)
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Host: {settings.HOST}")
    logger.info(f"Port: {settings.PORT}")
    logger.info(f"Debug Mode: {settings.DEBUG}")
    logger.info(f"API Docs: http://{settings.HOST}:{settings.PORT}/api/docs")
    logger.info("=" * 60)
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True,
    )

