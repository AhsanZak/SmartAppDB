"""
Advanced Notification System
Real-time notifications for users
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum

from app.core.logger import logger


class NotificationType(str, Enum):
    """Notification types."""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    SYSTEM = "system"


class NotificationPriority(str, Enum):
    """Notification priorities."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class NotificationSystem:
    """
    Manages user notifications.
    In production, this would use WebSockets or Server-Sent Events.
    """
    
    def __init__(self):
        # In-memory storage (use Redis in production)
        self.notifications: Dict[str, List[Dict[str, Any]]] = {}
    
    def create_notification(
        self,
        user_id: str,
        title: str,
        message: str,
        notification_type: NotificationType = NotificationType.INFO,
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Create a new notification.
        
        Args:
            user_id: User ID
            title: Notification title
            message: Notification message
            notification_type: Type of notification
            priority: Priority level
            data: Additional data
            
        Returns:
            Created notification
        """
        notification = {
            "id": f"notif_{datetime.utcnow().timestamp()}",
            "user_id": user_id,
            "title": title,
            "message": message,
            "type": notification_type.value,
            "priority": priority.value,
            "data": data or {},
            "read": False,
            "created_at": datetime.utcnow().isoformat(),
        }
        
        if user_id not in self.notifications:
            self.notifications[user_id] = []
        
        self.notifications[user_id].append(notification)
        
        logger.info(f"Created notification for user {user_id}: {title}")
        return notification
    
    def get_user_notifications(
        self,
        user_id: str,
        unread_only: bool = False,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Get user notifications."""
        user_notifs = self.notifications.get(user_id, [])
        
        if unread_only:
            user_notifs = [n for n in user_notifs if not n["read"]]
        
        # Sort by created_at (newest first)
        user_notifs.sort(key=lambda x: x["created_at"], reverse=True)
        
        return user_notifs[:limit]
    
    def mark_as_read(self, user_id: str, notification_id: str) -> bool:
        """Mark notification as read."""
        user_notifs = self.notifications.get(user_id, [])
        
        for notif in user_notifs:
            if notif["id"] == notification_id:
                notif["read"] = True
                logger.debug(f"Marked notification {notification_id} as read")
                return True
        
        return False
    
    def mark_all_as_read(self, user_id: str) -> int:
        """Mark all notifications as read."""
        user_notifs = self.notifications.get(user_id, [])
        count = 0
        
        for notif in user_notifs:
            if not notif["read"]:
                notif["read"] = True
                count += 1
        
        logger.info(f"Marked {count} notifications as read for user {user_id}")
        return count
    
    def delete_notification(self, user_id: str, notification_id: str) -> bool:
        """Delete a notification."""
        if user_id in self.notifications:
            original_count = len(self.notifications[user_id])
            self.notifications[user_id] = [
                n for n in self.notifications[user_id]
                if n["id"] != notification_id
            ]
            return len(self.notifications[user_id]) < original_count
        
        return False
    
    def notify_document_processed(self, user_id: str, document_name: str, success: bool):
        """Notify user about document processing."""
        if success:
            self.create_notification(
                user_id=user_id,
                title="تمت معالجة المستند",
                message=f"تمت معالجة المستند '{document_name}' بنجاح وأصبح جاهزاً للاستخدام",
                notification_type=NotificationType.SUCCESS,
                priority=NotificationPriority.MEDIUM,
            )
        else:
            self.create_notification(
                user_id=user_id,
                title="فشلت معالجة المستند",
                message=f"حدث خطأ أثناء معالجة المستند '{document_name}'",
                notification_type=NotificationType.ERROR,
                priority=NotificationPriority.HIGH,
            )
    
    def notify_kb_created(self, user_id: str, kb_name: str):
        """Notify user about KB creation."""
        self.create_notification(
            user_id=user_id,
            title="تم إنشاء قاعدة معرفية",
            message=f"تم إنشاء القاعدة المعرفية '{kb_name}' بنجاح",
            notification_type=NotificationType.SUCCESS,
        )


# Global instance
notification_system = NotificationSystem()

