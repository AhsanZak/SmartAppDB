"""
Advanced Permission System
Fine-grained access control
"""
from enum import Enum
from typing import List, Set
from app.modules.auth.models import User, UserRole
from app.core.logger import logger


class Permission(str, Enum):
    """System permissions."""
    
    # User management
    USER_CREATE = "user:create"
    USER_READ = "user:read"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    USER_MANAGE_ROLES = "user:manage_roles"
    
    # Knowledge Base
    KB_CREATE = "kb:create"
    KB_READ = "kb:read"
    KB_UPDATE = "kb:update"
    KB_DELETE = "kb:delete"
    KB_SHARE = "kb:share"
    
    # Documents
    DOC_UPLOAD = "doc:upload"
    DOC_READ = "doc:read"
    DOC_DELETE = "doc:delete"
    DOC_DOWNLOAD = "doc:download"
    
    # Chat
    CHAT_CREATE = "chat:create"
    CHAT_READ = "chat:read"
    CHAT_DELETE = "chat:delete"
    
    # Analytics
    ANALYTICS_VIEW = "analytics:view"
    ANALYTICS_EXPORT = "analytics:export"
    
    # System
    SYSTEM_SETTINGS = "system:settings"
    SYSTEM_LOGS = "system:logs"


class PermissionChecker:
    """Check user permissions."""
    
    # Role-based permissions mapping
    ROLE_PERMISSIONS: dict[UserRole, Set[Permission]] = {
        UserRole.ADMIN: {
            Permission.USER_CREATE,
            Permission.USER_READ,
            Permission.USER_UPDATE,
            Permission.USER_DELETE,
            Permission.USER_MANAGE_ROLES,
            Permission.KB_CREATE,
            Permission.KB_READ,
            Permission.KB_UPDATE,
            Permission.KB_DELETE,
            Permission.KB_SHARE,
            Permission.DOC_UPLOAD,
            Permission.DOC_READ,
            Permission.DOC_DELETE,
            Permission.DOC_DOWNLOAD,
            Permission.CHAT_CREATE,
            Permission.CHAT_READ,
            Permission.CHAT_DELETE,
            Permission.ANALYTICS_VIEW,
            Permission.ANALYTICS_EXPORT,
        },
        
        UserRole.USER: {
            Permission.KB_CREATE,
            Permission.KB_READ,
            Permission.KB_UPDATE,
            Permission.KB_DELETE,
            Permission.DOC_UPLOAD,
            Permission.DOC_READ,
            Permission.DOC_DELETE,
            Permission.DOC_DOWNLOAD,
            Permission.CHAT_CREATE,
            Permission.CHAT_READ,
            Permission.CHAT_DELETE,
            Permission.ANALYTICS_VIEW,
        },
    }
    
    @staticmethod
    def has_permission(user: User, permission: Permission) -> bool:
        """
        Check if user has specific permission.
        
        Args:
            user: User object
            permission: Permission to check
            
        Returns:
            True if user has permission
        """
        role_permissions = PermissionChecker.ROLE_PERMISSIONS.get(user.role, set())
        has_perm = permission in role_permissions
        
        if not has_perm:
            logger.warning(f"Permission denied: {user.email} attempted {permission}")
        
        return has_perm
    
    @staticmethod
    def has_any_permission(user: User, permissions: List[Permission]) -> bool:
        """Check if user has any of the given permissions."""
        return any(PermissionChecker.has_permission(user, p) for p in permissions)
    
    @staticmethod
    def has_all_permissions(user: User, permissions: List[Permission]) -> bool:
        """Check if user has all of the given permissions."""
        return all(PermissionChecker.has_permission(user, p) for p in permissions)
    
    @staticmethod
    def get_user_permissions(user: User) -> Set[Permission]:
        """Get all permissions for a user."""
        return PermissionChecker.ROLE_PERMISSIONS.get(user.role, set())


class ResourceOwnershipChecker:
    """
    Check resource ownership.
    Ensures users can only access their own resources.
    """
    
    @staticmethod
    def is_owner_or_admin(user: User, resource_user_id: str) -> bool:
        """
        Check if user owns the resource or is admin.
        
        Args:
            user: Current user
            resource_user_id: Resource owner ID
            
        Returns:
            True if user can access resource
        """
        # Admin can access all
        if user.role == UserRole.ADMIN:
            return True
        
        # User can access their own resources
        return user.id == resource_user_id
    
    @staticmethod
    def can_modify(user: User, resource_user_id: str) -> bool:
        """Check if user can modify resource."""
        return ResourceOwnershipChecker.is_owner_or_admin(user, resource_user_id)
    
    @staticmethod
    def can_delete(user: User, resource_user_id: str) -> bool:
        """Check if user can delete resource."""
        return ResourceOwnershipChecker.is_owner_or_admin(user, resource_user_id)


# Global instances
permission_checker = PermissionChecker()
ownership_checker = ResourceOwnershipChecker()

