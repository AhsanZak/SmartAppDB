"""
Data Privacy and Compliance Module
Ensures data privacy and GDPR/compliance
"""
from typing import Optional, Dict, Any
from datetime import datetime
from app.core.logger import logger
from pathlib import Path
import shutil

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.knowledge_bases.models import KnowledgeBase, Document, DocumentStatus
from app.modules.chat.models import Conversation, Message
from app.shared.qdrant_client import qdrant_service


class DataPrivacyManager:
    """
    Manages data privacy and compliance.
    Critical for user trust and legal compliance.
    """
    
    @staticmethod
    def anonymize_sensitive_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Anonymize sensitive data for logging/analytics.
        
        Args:
            data: Data dictionary
            
        Returns:
            Anonymized data
        """
        anonymized = data.copy()
        
        # List of sensitive fields
        sensitive_fields = [
            'password',
            'token',
            'secret',
            'api_key',
            'email',  # Partially anonymize
        ]
        
        for field in sensitive_fields:
            if field in anonymized:
                if field == 'email':
                    # Partially mask email
                    email = anonymized[field]
                    if '@' in email:
                        parts = email.split('@')
                        anonymized[field] = f"{parts[0][:2]}***@{parts[1]}"
                else:
                    anonymized[field] = "***REDACTED***"
        
        logger.debug("Anonymized sensitive data")
        return anonymized
    
    @staticmethod
    def encrypt_field(value: str, encryption_key: Optional[str] = None) -> str:
        """
        Encrypt sensitive field.
        
        Args:
            value: Value to encrypt
            encryption_key: Optional encryption key
            
        Returns:
            Encrypted value
        """
        # Simplified - in production use proper encryption (Fernet, AES)
        # For now, just return the value
        # TODO: Implement proper encryption
        return value
    
    @staticmethod
    def decrypt_field(encrypted_value: str, encryption_key: Optional[str] = None) -> str:
        """Decrypt sensitive field."""
        # TODO: Implement proper decryption
        return encrypted_value
    
    @staticmethod
    def data_retention_check(
        created_at: datetime,
        retention_days: int = 365,
    ) -> bool:
        """
        Check if data should be retained or deleted.
        
        Args:
            created_at: Data creation date
            retention_days: Retention period in days
            
        Returns:
            True if data should be retained
        """
        age_days = (datetime.utcnow() - created_at).days
        return age_days < retention_days
    
    @staticmethod
    def generate_privacy_report(user_id: str) -> Dict[str, Any]:
        """
        Generate privacy report for user (GDPR compliance).
        
        Args:
            user_id: User ID
            
        Returns:
            Privacy report
        """
        report = {
            "user_id": user_id,
            "generated_at": datetime.utcnow().isoformat(),
            "data_categories": {
                "personal_information": {
                    "description": "Name, email, preferences",
                    "purpose": "Account management",
                    "retention": "Until account deletion",
                },
                "usage_data": {
                    "description": "Queries, conversations, analytics",
                    "purpose": "Service improvement",
                    "retention": "365 days",
                },
                "documents": {
                    "description": "Uploaded documents and processed data",
                    "purpose": "Knowledge base functionality",
                    "retention": "Until manual deletion",
                },
            },
            "rights": {
                "access": "You can access all your data anytime",
                "rectification": "You can update your information",
                "erasure": "You can delete your account and all data",
                "portability": "You can export your data",
            },
        }
        
        logger.info(f"Generated privacy report for user {user_id}")
        return report
    
    @staticmethod
    def delete_user_data(user_id: str, db: Session) -> Dict[str, int]:
        """
        Complete data deletion for user (GDPR right to erasure).
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            Summary of deleted items
        """
        logger.warning(f"Complete data deletion requested for user {user_id}")

        summary = {
            "knowledge_bases": 0,
            "documents": 0,
            "conversations": 0,
            "messages": 0,
            "analytics": 0,
        }

        # Collect KB ids for the user
        user_kbs = db.query(KnowledgeBase).filter(KnowledgeBase.user_id == user_id).all()
        kb_ids = [kb.id for kb in user_kbs]
        summary["knowledge_bases"] = len(kb_ids)

        # Delete messages (joined via conversations -> user + kb scope)
        deleted_messages = db.query(Message).join(Conversation).filter(
            Conversation.user_id == user_id
        ).delete(synchronize_session=False)
        summary["messages"] = deleted_messages or 0

        # Delete conversations
        deleted_conversations = db.query(Conversation).filter(
            Conversation.user_id == user_id
        ).delete(synchronize_session=False)
        summary["conversations"] = deleted_conversations or 0

        # Delete documents and files
        deleted_documents = 0
        for kb_id in kb_ids:
            # Count docs
            kb_docs = db.query(Document).filter(Document.knowledge_base_id == kb_id).all()
            deleted_documents += len(kb_docs)
            # Delete files for this KB
            upload_dir = Path(settings.UPLOAD_DIR) / kb_id
            if upload_dir.exists():
                try:
                    shutil.rmtree(upload_dir)
                except Exception:
                    # Continue even if filesystem cleanup fails
                    pass
            # Delete Qdrant collection
            try:
                qdrant_service.delete_collection(kb_id)
            except Exception:
                pass
        summary["documents"] = deleted_documents

        # Delete Document rows
        db.query(Document).filter(Document.knowledge_base_id.in_(kb_ids)).delete(synchronize_session=False)

        # Finally delete KB rows
        db.query(KnowledgeBase).filter(KnowledgeBase.user_id == user_id).delete(synchronize_session=False)

        # Commit DB changes
        db.commit()

        logger.info(
            "User data deletion completed: KBs=%s, Docs=%s, Convs=%s, Msgs=%s",
            summary["knowledge_bases"],
            summary["documents"],
            summary["conversations"],
            summary["messages"],
        )
        return summary


# Global instance
data_privacy_manager = DataPrivacyManager()

