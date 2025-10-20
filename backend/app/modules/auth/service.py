"""
Auth Module - Business Logic Service
"""
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import uuid

from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.modules.auth.models import User, UserSession, UserRole, UserStatus
from app.modules.auth.schemas import UserRegister, UserLogin, AuthResponse, UserResponse, TokenResponse
from app.core.config import settings
from app.core.logger import logger


class AuthService:
    """Authentication service for user management."""
    
    @staticmethod
    def normalize_user_roles_and_statuses(db: Session) -> None:
        """One-time data fix: map legacy roles/statuses to the new enums.
        - SUPER_ADMIN -> ADMIN
        - GUEST -> USER
        - SUSPENDED/PENDING -> INACTIVE
        """
        # Use low-level driver SQL to bypass enum coercion
        conn = db.connection()
        try:
            conn.exec_driver_sql("UPDATE users SET role='ADMIN' WHERE role='SUPER_ADMIN'")
            conn.exec_driver_sql("UPDATE users SET role='USER' WHERE role='GUEST'")
            conn.exec_driver_sql("UPDATE users SET status='INACTIVE' WHERE status IN ('SUSPENDED','PENDING')")
            db.commit()
        except Exception:
            db.rollback()

    @staticmethod
    async def register_user(
        db: Session,
        user_data: UserRegister,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuthResponse:
        """Register a new user."""
        # Check if user exists
        existing_user = db.query(User).filter(User.email == user_data.email.lower()).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )
        
        # Create user
        user = User(
            id=str(uuid.uuid4()),
            email=user_data.email.lower(),
            password=get_password_hash(user_data.password),
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            language=user_data.language,
            role=UserRole.USER,
            status=UserStatus.ACTIVE,
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        # Create tokens
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)
        
        # Store refresh token
        await AuthService._create_session(
            db, user.id, refresh_token, user_agent, ip_address
        )
        
        logger.info(f"User registered: {user.email}")
        
        return AuthResponse(
            user=UserResponse.model_validate(user),
            tokens=TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token,
            ),
        )
    
    @staticmethod
    async def login_user(
        db: Session,
        login_data: UserLogin,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuthResponse:
        """Login user."""
        # Normalize legacy roles/statuses once (safe to run each login)
        try:
            AuthService.normalize_user_roles_and_statuses(db)
        except Exception:
            pass
        # Find user
        user = db.query(User).filter(User.email == login_data.email.lower()).first()
        
        if not user or not verify_password(login_data.password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )
        
        # Check user status
        if user.status != UserStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="الحساب غير نشط. يرجى التواصل مع المدير.",
            )
        
        # Create tokens
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)
        
        # Store refresh token
        await AuthService._create_session(
            db, user.id, refresh_token, user_agent, ip_address
        )
        
        # Update last login
        user.last_login_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"User logged in: {user.email}")
        
        return AuthResponse(
            user=UserResponse.model_validate(user),
            tokens=TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token,
            ),
        )
    
    @staticmethod
    async def refresh_token(db: Session, refresh_token: str) -> TokenResponse:
        """Refresh access token."""
        # Verify token
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )
        
        user_id = payload.get("sub")
        
        # Check if session exists
        session = db.query(UserSession).filter(
            UserSession.refresh_token == refresh_token,
            UserSession.user_id == user_id,
        ).first()
        
        if not session or session.expires_at < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token expired or invalid",
            )
        
        # Create new tokens
        new_access_token = create_access_token(subject=user_id)
        new_refresh_token = create_refresh_token(subject=user_id)
        
        # Update session
        session.refresh_token = new_refresh_token
        session.expires_at = datetime.utcnow() + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
        db.commit()
        
        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
        )
    
    @staticmethod
    async def logout(
        db: Session,
        user_id: str,
        refresh_token: Optional[str] = None,
    ) -> None:
        """Logout user by invalidating refresh token."""
        if refresh_token:
            db.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.refresh_token == refresh_token,
            ).delete()
        else:
            db.query(UserSession).filter(UserSession.user_id == user_id).delete()
        
        db.commit()
        logger.info(f"User logged out: {user_id}")
    
    @staticmethod
    async def change_password(
        db: Session,
        user_id: str,
        current_password: str,
        new_password: str,
    ) -> None:
        """Change user password."""
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user or not verify_password(current_password, user.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )
        
        # Update password
        user.password = get_password_hash(new_password)
        db.commit()
        
        # Invalidate all sessions
        db.query(UserSession).filter(UserSession.user_id == user_id).delete()
        db.commit()
        
        logger.info(f"Password changed for user: {user.email}")
    
    @staticmethod
    async def _create_session(
        db: Session,
        user_id: str,
        refresh_token: str,
        user_agent: Optional[str],
        ip_address: Optional[str],
    ) -> UserSession:
        """Create a new user session."""
        session = UserSession(
            id=str(uuid.uuid4()),
            user_id=user_id,
            refresh_token=refresh_token,
            user_agent=user_agent,
            ip_address=ip_address,
            expires_at=datetime.utcnow() + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            ),
        )
        
        db.add(session)
        db.commit()
        return session


# Global instance
auth_service = AuthService()

