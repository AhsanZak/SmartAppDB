"""
Database Initialization Script
Creates database schema and initial admin user
"""
import asyncio
import uuid
from sqlalchemy.orm import Session

from app.core.database import engine, Base, SessionLocal
from app.core.security import get_password_hash
from app.core.logger import logger

# Import all models to register them with Base
from app.modules.auth.models import User, UserRole, UserStatus, UserSession
from app.modules.knowledge_bases.models import KnowledgeBase, Document, KnowledgeBaseStatus, DocumentStatus
from app.modules.chat.models import Conversation, Message, MessageRole
from app.modules.analytics.models import QueryAnalytics, UsageStatistics, PerformanceMetrics


def create_tables():
    """Create all database tables."""
    logger.info("Creating database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Database tables created successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to create tables: {e}")
        return False


def create_admin_user(db: Session):
    """Create initial admin user if not exists."""
    try:
        # Check if admin exists
        admin = db.query(User).filter(
            User.role == UserRole.SUPER_ADMIN
        ).first()
        
        if admin:
            logger.info("Admin user already exists")
            return
        
        # Create admin user
        admin_user = User(
            id=str(uuid.uuid4()),
            email="admin@smartmijharr.com",
            password=get_password_hash("Admin@123456"),  # Change this!
            first_name="Admin",
            last_name="User",
            role=UserRole.SUPER_ADMIN,
            status=UserStatus.ACTIVE,
            language="ar",
        )
        
        db.add(admin_user)
        db.commit()
        
        logger.info("=" * 60)
        logger.info("✅ Admin user created successfully")
        logger.info("=" * 60)
        logger.info("Email: admin@smartmijharr.com")
        logger.info("Password: Admin@123456")
        logger.info("⚠️  IMPORTANT: Change this password after first login!")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ Failed to create admin user: {e}")
        db.rollback()


def init_database():
    """Initialize database with tables and admin user."""
    logger.info("=" * 60)
    logger.info("🗄️  Initializing SmartMijharrDB Database")
    logger.info("=" * 60)
    
    # Create tables
    if not create_tables():
        return False
    
    # Create admin user
    db = SessionLocal()
    try:
        create_admin_user(db)
    finally:
        db.close()
    
    logger.info("=" * 60)
    logger.info("✅ Database initialization completed!")
    logger.info("=" * 60)
    return True


if __name__ == "__main__":
    init_database()

