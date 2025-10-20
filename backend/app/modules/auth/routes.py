"""
Auth Module - API Routes
"""
from fastapi import APIRouter, Depends, Request, HTTPException, status
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_current_active_user
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    UserRegister,
    UserLogin,
    AuthResponse,
    TokenResponse,
    TokenRefresh,
    PasswordChange,
    UserResponse,
)
from app.modules.auth.service import auth_service
from app.modules.knowledge_bases.data_privacy import data_privacy_manager

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse)
async def register(
    user_data: UserRegister,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Register a new user (admin only)."""
    if getattr(current_user, "role", None) != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Registration is disabled. Contact admin.")
    return await auth_service.register_user(
        db=db,
        user_data=user_data,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db),
):
    """Login user."""
    return await auth_service.login_user(
        db=db,
        login_data=login_data,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    token_data: TokenRefresh,
    db: Session = Depends(get_db),
):
    """Refresh access token."""
    return await auth_service.refresh_token(db=db, refresh_token=token_data.refresh_token)


@router.post("/logout")
async def logout(
    token_data: TokenRefresh,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Logout user."""
    await auth_service.logout(
        db=db,
        user_id=current_user.id,
        refresh_token=token_data.refresh_token,
    )
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user),
):
    """Get current user information."""
    return current_user


@router.post("/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Change user password."""
    await auth_service.change_password(
        db=db,
        user_id=current_user.id,
        current_password=password_data.current_password,
        new_password=password_data.new_password,
    )
    return {"message": "Password changed successfully"}


# --------------------- Admin User Management ---------------------

class AdminCreateUser(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    first_name: str = Field(..., min_length=2, max_length=50)
    last_name: str = Field(..., min_length=2, max_length=50)
    language: str = Field(default="ar", pattern="^(ar|en)$")
    role: Optional[str] = Field(default="USER", pattern="^(USER|ADMIN)$")


class AdminUpdateUser(BaseModel):
    first_name: Optional[str] = Field(None, min_length=2, max_length=50)
    last_name: Optional[str] = Field(None, min_length=2, max_length=50)
    role: Optional[str] = Field(None, pattern="^(USER|ADMIN)$")
    status: Optional[str] = Field(None, pattern="^(ACTIVE|INACTIVE)$")
    language: Optional[str] = Field(None, pattern="^(ar|en)$")


@router.get("/admin/users", response_model=List[UserResponse])
async def admin_list_users(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    if getattr(current_user, "role", None) != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [UserResponse.model_validate(u) for u in users]


@router.post("/admin/users", response_model=UserResponse)
async def admin_create_user(
    payload: AdminCreateUser,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    if getattr(current_user, "role", None) != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    # Reuse register logic but without issuing tokens
    from app.core.security import get_password_hash
    from app.modules.auth.models import User as UserModel, UserRole, UserStatus
    import uuid

    exists = db.query(UserModel).filter(UserModel.email == payload.email.lower()).first()
    if exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    # Role: default USER; allow only USER or ADMIN
    desired_role = UserRole.USER
    try:
        if getattr(payload, "role", None):
            desired_role = UserRole(payload.role) if payload.role in ("USER", "ADMIN") else UserRole.USER
    except Exception:
        desired_role = UserRole.USER

    user = UserModel(
        id=str(uuid.uuid4()),
        email=payload.email.lower(),
        password=get_password_hash(payload.password),
        first_name=payload.first_name,
        last_name=payload.last_name,
        language=payload.language,
        role=desired_role,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.put("/admin/users/{user_id}", response_model=UserResponse)
async def admin_update_user(
    user_id: str,
    payload: AdminUpdateUser,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    if getattr(current_user, "role", None) != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    update = payload.model_dump(exclude_unset=True)
    # Normalize enums if provided
    from app.modules.auth.models import UserRole, UserStatus
    if "role" in update and update["role"]:
        try:
            role_val = UserRole(update["role"])  # type: ignore
            if role_val not in (UserRole.USER, UserRole.ADMIN):
                raise ValueError()
            target.role = role_val
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid role (allowed: USER, ADMIN)")
        update.pop("role", None)
    if "status" in update and update["status"]:
        try:
            target.status = UserStatus(update["status"])  # type: ignore
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid status")
        update.pop("status", None)
    for k, v in update.items():
        setattr(target, k, v)
    db.commit()
    db.refresh(target)
    return UserResponse.model_validate(target)


@router.delete("/admin/users/{user_id}")
async def admin_delete_user(
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Admin: Delete a user and all their data."""
    # Only allow admins
    if getattr(current_user, "role", None) != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    # Ensure target exists
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Delete all user data
    summary = data_privacy_manager.delete_user_data(user_id=user_id, db=db)

    # Delete the user record
    db.delete(target)
    db.commit()

    return {"message": "User and all data deleted", "summary": summary}

