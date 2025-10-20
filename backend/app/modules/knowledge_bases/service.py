"""
Knowledge Bases Module - Business Logic Service
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status, UploadFile
from pathlib import Path
import uuid
import os
import shutil

from app.modules.knowledge_bases.models import KnowledgeBase, Document, KnowledgeBaseStatus, DocumentStatus
from app.modules.chat.models import Conversation, Message
from app.modules.knowledge_bases.schemas import KnowledgeBaseCreate, KnowledgeBaseUpdate
from app.modules.knowledge_bases.rag_service import rag_service
from app.shared.qdrant_client import qdrant_service
from app.core.config import settings
from app.core.logger import logger


class KnowledgeBaseService:
    """Service for managing knowledge bases and documents."""
    
    @staticmethod
    async def create_knowledge_base(
        db: Session,
        kb_data: KnowledgeBaseCreate,
        user_id: str,
    ) -> KnowledgeBase:
        """Create a new knowledge base."""
        # Check if knowledge base with same name exists for this user
        existing = db.query(KnowledgeBase).filter(
            KnowledgeBase.user_id == user_id,
            KnowledgeBase.name == kb_data.name,
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"قاعدة معرفية بالاسم '{kb_data.name}' موجودة مسبقاً. الرجاء اختيار اسم آخر.",
            )
        
        kb_id = str(uuid.uuid4())
        
        kb = KnowledgeBase(
            id=kb_id,
            name=kb_data.name,
            description=kb_data.description,
            user_id=user_id,
            language=kb_data.language,
            status=KnowledgeBaseStatus.ACTIVE,
            settings=kb_data.settings,
        )
        
        try:
            db.add(kb)
            db.commit()
            db.refresh(kb)
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"قاعدة معرفية بالاسم '{kb_data.name}' موجودة مسبقاً. الرجاء اختيار اسم آخر.",
            )
        
        # Create Qdrant collection
        try:
            success = qdrant_service.create_collection(
                kb_id=kb_id,
                vector_size=settings.EMBEDDING_DIM,
            )
            
            if not success:
                logger.warning(f"Qdrant collection creation failed for KB {kb_id}, but continuing")
        except Exception as e:
            logger.error(f"Qdrant error: {e}")
            logger.warning("Continuing without Qdrant - documents cannot be processed until Qdrant is available")
        
        logger.info(f"Created knowledge base: {kb.id} - {kb.name}")
        return kb
    
    @staticmethod
    async def get_knowledge_base(
        db: Session,
        kb_id: str,
        user_id: str,
    ) -> KnowledgeBase:
        """Get knowledge base by ID."""
        kb = db.query(KnowledgeBase).filter(
            KnowledgeBase.id == kb_id,
            KnowledgeBase.user_id == user_id,
        ).first()
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found",
            )
        
        return kb
    
    @staticmethod
    async def list_knowledge_bases(
        db: Session,
        user_id: str,
        skip: int = 0,
        limit: int = 100,
    ) -> List[KnowledgeBase]:
        """List user's knowledge bases."""
        from sqlalchemy import func
        
        kbs = db.query(KnowledgeBase).filter(
            KnowledgeBase.user_id == user_id
        ).order_by(KnowledgeBase.created_at.desc()).offset(skip).limit(limit).all()
        
        # Add document count to each KB
        for kb in kbs:
            doc_count = db.query(func.count(Document.id)).filter(
                Document.knowledge_base_id == kb.id,
                Document.status != DocumentStatus.DELETED,
            ).scalar() or 0
            kb.document_count = doc_count
        
        return kbs
    
    @staticmethod
    async def update_knowledge_base(
        db: Session,
        kb_id: str,
        kb_data: KnowledgeBaseUpdate,
        user_id: str,
    ) -> KnowledgeBase:
        """Update knowledge base."""
        kb = await KnowledgeBaseService.get_knowledge_base(db, kb_id, user_id)
        
        update_data = kb_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(kb, field, value)
        
        db.commit()
        db.refresh(kb)
        
        logger.info(f"Updated knowledge base: {kb.id}")
        return kb
    
    @staticmethod
    async def delete_knowledge_base(
        db: Session,
        kb_id: str,
        user_id: str,
    ) -> bool:
        """Delete knowledge base and all associated data."""
        kb = await KnowledgeBaseService.get_knowledge_base(db, kb_id, user_id)
        
        # Explicitly delete conversations and messages linked to this KB
        # This protects against environments where FK ON DELETE CASCADE is not enforced
        try:
            # Delete messages via join to limit scope
            db.query(Message).join(Conversation).filter(
                Conversation.knowledge_base_id == kb_id,
                Conversation.user_id == user_id,
            ).delete(synchronize_session=False)
            
            # Delete conversations of this KB
            db.query(Conversation).filter(
                Conversation.knowledge_base_id == kb_id,
                Conversation.user_id == user_id,
            ).delete(synchronize_session=False)
            db.commit()
        except Exception:
            db.rollback()
            # Continue; final db.delete(kb) below will still remove remaining rows with CASCADE if available
            pass
        
        # Delete Qdrant collection
        qdrant_service.delete_collection(kb_id)
        
        # Delete uploaded files
        upload_dir = Path(settings.UPLOAD_DIR) / kb_id
        if upload_dir.exists():
            shutil.rmtree(upload_dir)
        
        # Delete from database
        db.delete(kb)
        db.commit()
        
        logger.info(f"Deleted knowledge base: {kb_id}")
        return True
    
    @staticmethod
    async def upload_document(
        db: Session,
        kb_id: str,
        user_id: str,
        file: UploadFile,
    ) -> Document:
        """Upload and process a document."""
        kb = await KnowledgeBaseService.get_knowledge_base(db, kb_id, user_id)
        
        # Validate file type
        file_ext = Path(file.filename).suffix.lower().lstrip('.')
        if file_ext not in settings.allowed_extensions_list:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not allowed. Allowed types: {', '.join(settings.allowed_extensions_list)}",
            )
        
        # Create document record
        doc_id = str(uuid.uuid4())
        file_name = f"{doc_id}.{file_ext}"
        
        document = Document(
            id=doc_id,
            knowledge_base_id=kb_id,
            file_name=file_name,
            original_name=file.filename,
            file_type=file_ext,
            file_size=0,
            status=DocumentStatus.UPLOADING,
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        try:
            # Save file
            upload_dir = Path(settings.UPLOAD_DIR) / kb_id
            upload_dir.mkdir(parents=True, exist_ok=True)
            
            file_path = upload_dir / file_name
            
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)
            
            # Update file size
            document.file_size = os.path.getsize(file_path)
            document.status = DocumentStatus.PROCESSING
            db.commit()
            
            # Process document
            logger.info(f"Processing document: {file.filename}")
            chunk_count, vector_ids = await rag_service.process_document(
                kb_id=kb_id,
                document_id=doc_id,
                file_path=str(file_path),
                file_type=file_ext,
                metadata={
                    "original_name": file.filename,
                    "kb_id": kb_id,
                },
            )
            
            # Update document
            document.chunks = chunk_count
            document.vector_ids = vector_ids
            document.status = DocumentStatus.READY
            db.commit()
            db.refresh(document)
            
            logger.info(f"Document processed successfully: {doc_id}")
            return document
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            
            document.status = DocumentStatus.FAILED
            document.processing_error = str(e)
            db.commit()
            
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to process document: {str(e)}",
            )
    
    @staticmethod
    async def retry_document_processing(
        db: Session,
        document_id: str,
        user_id: str,
    ) -> Document:
        """Retry processing a failed document."""
        document = db.query(Document).join(KnowledgeBase).filter(
            Document.id == document_id,
            KnowledgeBase.user_id == user_id,
        ).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="المستند غير موجود",
            )
        
        if document.status != DocumentStatus.FAILED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="يمكن فقط إعادة معالجة المستندات الفاشلة",
            )
        
        # Reset document status
        document.status = DocumentStatus.PROCESSING
        document.processing_error = None
        db.commit()
        
        # Re-process the document (background task would be better)
        file_path = Path(settings.UPLOAD_DIR) / document.knowledge_base_id / document.file_name
        
        if not file_path.exists():
            document.status = DocumentStatus.FAILED
            document.processing_error = "الملف المصدر غير موجود"
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="ملف المصدر غير موجود",
            )
        
        try:
            # Process document
            chunk_count, vector_ids = await rag_service.process_document(
                kb_id=document.knowledge_base_id,
                document_id=document.id,
                file_path=str(file_path),
                file_type=document.file_type,
                metadata={"language": document.extra_metadata.get("language") if document.extra_metadata else None},
            )
            
            # Update document status
            document.status = DocumentStatus.READY
            document.chunks = chunk_count
            document.vector_ids = vector_ids
            db.commit()
            
            logger.info(f"Successfully retried document processing: {document.id}")
            return document
        except Exception as e:
            logger.error(f"Retry failed: {e}")
            document.status = DocumentStatus.FAILED
            document.processing_error = str(e)
            db.commit()
            raise
    
    @staticmethod
    async def rebuild_collection(
        db: Session,
        kb_id: str,
        user_id: str,
    ) -> dict:
        """Rebuild Qdrant collection from existing documents."""
        # Get knowledge base
        kb = db.query(KnowledgeBase).filter(
            KnowledgeBase.id == kb_id,
            KnowledgeBase.user_id == user_id,
        ).first()
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found",
            )
        
        # Get all ready documents
        documents = db.query(Document).filter(
            Document.knowledge_base_id == kb_id,
            Document.status == DocumentStatus.READY,
        ).all()
        
        if not documents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="لا توجد مستندات مكتملة لإعادة البناء",
            )
        
        logger.info(f"Rebuilding collection for KB {kb_id} with {len(documents)} documents")
        
        try:
            # Delete existing collection if exists
            qdrant_service.delete_collection(kb_id)
            logger.info(f"Deleted existing collection: {kb_id}")
            
            # Create new collection
            qdrant_service.create_collection(kb_id)
            logger.info(f"Created new collection: {kb_id}")
            
            # Re-process each document
            success_count = 0
            failed_count = 0
            
            for document in documents:
                try:
                    file_path = Path(settings.UPLOAD_DIR) / kb_id / document.file_name
                    
                    if not file_path.exists():
                        logger.warning(f"File not found for document {document.id}: {file_path}")
                        document.status = DocumentStatus.FAILED
                        document.processing_error = "الملف المصدر غير موجود"
                        failed_count += 1
                        continue
                    
                    # Re-process document
                    document.status = DocumentStatus.PROCESSING
                    document.processing_error = None
                    db.commit()
                    
                    chunk_count, vector_ids = await rag_service.process_document(
                        kb_id=kb_id,
                        document_id=document.id,
                        file_path=str(file_path),
                        file_type=document.file_type,
                        metadata={"language": document.extra_metadata.get("language") if document.extra_metadata else None},
                    )
                    
                    # Update document status
                    document.status = DocumentStatus.READY
                    document.chunks = chunk_count
                    document.vector_ids = vector_ids
                    db.commit()
                    
                    success_count += 1
                    logger.info(f"Re-processed document {document.id}")
                    
                except Exception as e:
                    logger.error(f"Failed to re-process document {document.id}: {e}")
                    document.status = DocumentStatus.FAILED
                    document.processing_error = str(e)
                    db.commit()
                    failed_count += 1
            
            logger.info(f"Collection rebuild complete: {success_count} success, {failed_count} failed")
            
            return {
                "message": "تم إعادة بناء القاعدة المعرفية بنجاح",
                "total_documents": len(documents),
                "success_count": success_count,
                "failed_count": failed_count,
            }
            
        except Exception as e:
            logger.error(f"Error rebuilding collection: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"فشل في إعادة بناء القاعدة المعرفية: {str(e)}",
            )
    
    @staticmethod
    async def delete_document(
        db: Session,
        doc_id: str,
        user_id: str,
    ) -> bool:
        """Delete a document."""
        document = db.query(Document).join(KnowledgeBase).filter(
            Document.id == doc_id,
            KnowledgeBase.user_id == user_id,
        ).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )
        
        # Delete vectors from Qdrant
        if document.vector_ids:
            await rag_service.delete_document_vectors(
                kb_id=document.knowledge_base_id,
                vector_ids=document.vector_ids,
            )
        
        # Delete file
        file_path = Path(settings.UPLOAD_DIR) / document.knowledge_base_id / document.file_name
        if file_path.exists():
            file_path.unlink()
        
        # Delete from database
        db.delete(document)
        db.commit()
        
        logger.info(f"Deleted document: {doc_id}")
        return True


# Global instance
kb_service = KnowledgeBaseService()

