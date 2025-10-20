"""
Chat Module - Business Logic Service
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import uuid
import time

from app.modules.chat.models import Conversation, Message, MessageRole
from app.modules.knowledge_bases.models import KnowledgeBase
from app.modules.chat.schemas import ConversationCreate, ChatRequest, MessageResponse
from app.modules.knowledge_bases.rag_service import rag_service
from app.modules.knowledge_bases.advanced_rag import advanced_rag
from app.modules.chat.analytics_middleware import chat_analytics_tracker
from app.shared.response_validator import response_validator
from app.core.logger import logger


class ChatService:
    """Service for managing conversations and chat."""
    
    @staticmethod
    async def create_conversation(
        db: Session,
        conv_data: ConversationCreate,
        user_id: str,
    ) -> Conversation:
        """Create a new conversation."""
        kb = db.query(KnowledgeBase).filter(
            KnowledgeBase.id == conv_data.knowledge_base_id,
            KnowledgeBase.user_id == user_id,
        ).first()
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found",
            )
        
        conversation = Conversation(
            id=str(uuid.uuid4()),
            knowledge_base_id=conv_data.knowledge_base_id,
            user_id=user_id,
            title=conv_data.title or "New Conversation",
            language=conv_data.language,
        )
        
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        
        logger.info(f"Created conversation: {conversation.id}")
        return conversation
    
    @staticmethod
    async def get_conversation(
        db: Session,
        conversation_id: str,
        user_id: str,
    ) -> Conversation:
        """Get conversation by ID."""
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
        
        return conversation
    
    @staticmethod
    async def list_conversations(
        db: Session,
        kb_id: str,
        user_id: str,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Conversation]:
        """List conversations for a knowledge base."""
        conversations = db.query(Conversation).filter(
            Conversation.knowledge_base_id == kb_id,
            Conversation.user_id == user_id,
        ).order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
        
        return conversations
    
    @staticmethod
    async def chat(
        db: Session,
        kb_id: str,
        user_id: str,
        chat_request: ChatRequest,
    ) -> Dict[str, Any]:
        """Process chat message and generate response."""
        # Check if knowledge base exists
        kb = db.query(KnowledgeBase).filter(
            KnowledgeBase.id == kb_id,
            KnowledgeBase.user_id == user_id,
        ).first()
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="القاعدة المعرفية غير موجودة",
            )
        
        # Check if knowledge base has documents
        from app.modules.knowledge_bases.models import Document, DocumentStatus
        doc_count = db.query(Document).filter(
            Document.knowledge_base_id == kb_id,
            Document.status == DocumentStatus.READY,
        ).count()
        
        if doc_count == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="⚠️ لا توجد مستندات في هذه القاعدة المعرفية. الرجاء رفع بعض المستندات أولاً قبل بدء المحادثة.",
            )
        
        conversation = None
        if chat_request.conversation_id:
            conversation = await ChatService.get_conversation(
                db, chat_request.conversation_id, user_id
            )
        else:
            conversation = await ChatService.create_conversation(
                db,
                ConversationCreate(
                    knowledge_base_id=kb_id,
                    title=chat_request.message[:50],
                ),
                user_id,
            )
        
        language = conversation.language
        
        # Start timing for analytics
        start_time = time.time()
        
        # Create user message
        user_message = Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content=chat_request.message,
        )
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
        
        try:
            # Search for relevant chunks
            logger.info(f"Searching relevant chunks for: {chat_request.message}")
            # Calculate top_k from context_window
            top_k = max(3, min(20, chat_request.context_window // 500))
            relevant_chunks = await rag_service.search_relevant_chunks(
                kb_id=kb_id,
                query=chat_request.message,
                top_k=top_k,
            )
            
            # Check if we have chunks
            if not relevant_chunks or len(relevant_chunks) == 0:
                warning_msg = "⚠️ تحذير: لم يتم العثور على معلومات ذات صلة في القاعدة المعرفية. تأكد من أن:\n1. Qdrant قيد التشغيل\n2. القاعدة المعرفية تحتوي على مستندات معالجة\n3. السؤال متعلق بمحتوى المستندات"
            
            # Check relevance scores of found chunks
            elif relevant_chunks:
                avg_score = sum(chunk.get("score", 0) for chunk in relevant_chunks) / len(relevant_chunks)
                if avg_score < 0.4:  # Very low relevance
                    warning_msg = f"⚠️ تحذير: المعلومات الموجودة في القاعدة المعرفية لها صلة محدودة جداً بسؤالك (درجة الصلة: {avg_score:.2f}). قد لا تكون الإجابة دقيقة."
                    
                    assistant_message = Message(
                        id=str(uuid.uuid4()),
                        conversation_id=conversation.id,
                        role=MessageRole.ASSISTANT,
                        content=warning_msg,
                    )
                    db.add(assistant_message)
                    db.commit()
                    db.refresh(assistant_message)
                    
                    return {
                        "conversation_id": conversation.id,
                        "user_message": MessageResponse.model_validate(user_message).model_dump(),
                        "assistant_message": MessageResponse.model_validate(assistant_message).model_dump(),
                        "sources": [],  # No sources for low relevance
                    }
                
                    assistant_message = Message(
                        id=str(uuid.uuid4()),
                        conversation_id=conversation.id,
                        role=MessageRole.ASSISTANT,
                        content=warning_msg,
                    )
                    db.add(assistant_message)
                    db.commit()
                    db.refresh(assistant_message)
                    
                    return {
                        "conversation_id": conversation.id,
                        "user_message": MessageResponse.model_validate(user_message).model_dump(),
                        "assistant_message": MessageResponse.model_validate(assistant_message).model_dump(),
                        "sources": [],
                    }
            
            # Get chat history
            history_messages = db.query(Message).filter(
                Message.conversation_id == conversation.id
            ).order_by(Message.created_at.desc()).limit(10).all()
            
            chat_history = [
                {"role": msg.role.value.lower(), "content": msg.content}
                for msg in reversed(history_messages[1:])
            ]
            
            # Compress context for better performance
            contexts = [chunk["payload"]["text"] for chunk in relevant_chunks]
            compressed_context = await advanced_rag.context_compression(
                query=chat_request.message,
                contexts=contexts,
                language=language,
            )
            
            # Update chunks with compressed context
            if compressed_context:
                relevant_chunks[0]["payload"]["text"] = compressed_context
                relevant_chunks = relevant_chunks[:1]
            
            # Generate answer
            logger.info(f"Generating answer with {len(relevant_chunks)} chunks")
            answer = await rag_service.generate_answer(
                query=chat_request.message,
                context_chunks=relevant_chunks,
                language=language,
                chat_history=chat_history,
                temperature=chat_request.temperature,
            )
            
            # Validate response using intelligent validator
            validation_result = response_validator.validate_response(
                query=chat_request.message,
                response=answer,
                context_chunks=relevant_chunks,
                language=language
            )
            
            logger.info(f"Response validation: valid={validation_result.is_valid}, confidence={validation_result.confidence:.2f}")
            
            if not validation_result.is_valid:
                logger.warning(f"Response validation issues: {validation_result.issues}")
                
                # Generate corrected response
                corrected_answer = response_validator.generate_corrected_response(
                    original_response=answer,
                    context_chunks=relevant_chunks,
                    validation_result=validation_result,
                    query=chat_request.message
                )
                
                answer = corrected_answer
                logger.info("Response corrected using intelligent validator")
            
            # Prepare sources based on validation
            if validation_result.is_valid and validation_result.confidence >= 0.6:
                sources = [
                    {
                        "text": chunk["payload"]["text"][:200] + "...",
                        "score": chunk["score"],
                        "chunk_index": chunk["payload"].get("chunk_index", 0),
                        "document_id": chunk["payload"].get("document_id"),
                    }
                    for chunk in relevant_chunks[:3]
                ]
            else:
                # Don't show sources for low-quality responses
                sources = []
            
            # Create assistant message
            assistant_message = Message(
                id=str(uuid.uuid4()),
                conversation_id=conversation.id,
                role=MessageRole.ASSISTANT,
                content=answer,
                sources=sources,
            )
            db.add(assistant_message)
            db.commit()
            db.refresh(assistant_message)
            
            logger.info(f"Chat response generated successfully")
            
            # Track analytics
            avg_relevance = sum(c.get("score", 0) for c in relevant_chunks) / len(relevant_chunks) if relevant_chunks else None
            await chat_analytics_tracker.track_chat_query(
                db=db,
                user_id=user_id,
                kb_id=kb_id,
                conversation_id=conversation.id,
                query=chat_request.message,
                language=language,
                start_time=start_time,
                chunks_retrieved=len(relevant_chunks),
                relevance_score=avg_relevance,
            )
            
            # Convert SQLAlchemy models to dicts for JSON serialization
            from app.modules.chat.schemas import MessageResponse
            
            return {
                "conversation_id": conversation.id,
                "user_message": MessageResponse.model_validate(user_message).model_dump(),
                "assistant_message": MessageResponse.model_validate(assistant_message).model_dump(),
                "sources": sources,
            }
            
        except Exception as e:
            logger.error(f"Error generating chat response: {e}")
            
            # Provide more specific error messages
            error_message = str(e)
            if "All connection attempts failed" in error_message or "Connection refused" in error_message:
                if "Ollama" in error_message or "generate" in error_message.lower():
                    error_detail = "⚠️ خطأ: خادم الذكاء الاصطناعي (Ollama) غير متاح. الرجاء التحقق من الاتصال."
                elif "Qdrant" in error_message or "vector" in error_message.lower():
                    error_detail = "⚠️ خطأ: قاعدة البيانات المتجهة (Qdrant) غير متاحة. الرجاء التحقق من الاتصال."
                else:
                    error_detail = "⚠️ خطأ في الاتصال: الرجاء التحقق من تشغيل جميع الخدمات المطلوبة."
            else:
                error_detail = f"فشل في إنشاء الرد: {error_message}"
            
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=error_detail,
            )
    
    @staticmethod
    async def delete_conversation(
        db: Session,
        conversation_id: str,
        user_id: str,
    ) -> bool:
        """Delete a conversation."""
        conversation = await ChatService.get_conversation(db, conversation_id, user_id)
        
        db.delete(conversation)
        db.commit()
        
        logger.info(f"Deleted conversation: {conversation_id}")
        return True


# Global instance
chat_service = ChatService()

