"""
Chat Module - API Routes with Streaming Support
"""
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.deps import get_current_active_user
from app.modules.auth.models import User
from app.modules.chat.schemas import (
    ConversationCreate,
    ConversationUpdate,
    ConversationResponse,
    ConversationWithMessages,
    ChatRequest,
)
from app.modules.chat.models import Conversation
from fastapi import HTTPException, status
from app.modules.chat.service import chat_service
from app.modules.chat.streaming_service import streaming_service
from app.modules.knowledge_bases.rag_service import rag_service

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    conv_data: ConversationCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Create a new conversation."""
    return await chat_service.create_conversation(
        db=db,
        conv_data=conv_data,
        user_id=current_user.id,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationWithMessages)
async def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Get a conversation with all its messages."""
    return await chat_service.get_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )


@router.get("/knowledge-bases/{kb_id}/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    kb_id: str,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """List all conversations for a knowledge base."""
    return await chat_service.list_conversations(
        db=db,
        kb_id=kb_id,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )


@router.post("/knowledge-bases/{kb_id}/chat")
async def chat(
    kb_id: str,
    chat_request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Send a chat message and get AI response (with streaming support)."""
    if chat_request.stream:
        # Return streaming response with conversation management
        import json
        import uuid
        from app.modules.chat.models import Message, MessageRole
        
        async def generate_stream():
            # Create or get conversation
            conversation = None
            if chat_request.conversation_id:
                conversation = await chat_service.get_conversation(
                    db, chat_request.conversation_id, current_user.id
                )
            else:
                conversation = await chat_service.create_conversation(
                    db,
                    ConversationCreate(
                        knowledge_base_id=kb_id,
                        title=chat_request.message[:50],
                    ),
                    current_user.id,
                )
            
            # Send conversation_id first
            yield f"data: {json.dumps({'type': 'conversation_id', 'conversation_id': conversation.id})}\n\n"
            
            # Save user message
            user_message = Message(
                id=str(uuid.uuid4()),
                conversation_id=conversation.id,
                role=MessageRole.USER,
                content=chat_request.message,
            )
            db.add(user_message)
            db.commit()
            
            # Get chat history for context
            history_messages = db.query(Message).filter(
                Message.conversation_id == conversation.id
            ).order_by(Message.created_at.desc()).limit(10).all()
            
            chat_history = [
                {"role": msg.role.value.lower(), "content": msg.content}
                for msg in reversed(history_messages[1:])  # Exclude the current user message
            ]
            
            # Get relevant chunks (calculate top_k from context_window)
            # Assuming ~500 tokens per chunk on average
            top_k = max(3, min(20, chat_request.context_window // 500))
            chunks = await rag_service.search_relevant_chunks(
                kb_id, 
                chat_request.message,
                top_k=top_k
            )
            
            # Check if we have chunks - if not, send a warning message
            if not chunks or len(chunks) == 0:
                warning_msg = "⚠️ تحذير: لم يتم العثور على معلومات ذات صلة في القاعدة المعرفية. تأكد من أن:\n1. Qdrant قيد التشغيل\n2. القاعدة المعرفية تحتوي على مستندات معالجة\n3. السؤال متعلق بمحتوى المستندات"
                yield f"data: {json.dumps({'type': 'token', 'content': warning_msg})}\n\n"
                
                # Save warning as assistant message
                assistant_message = Message(
                    id=str(uuid.uuid4()),
                    conversation_id=conversation.id,
                    role=MessageRole.ASSISTANT,
                    content=warning_msg,
                )
                db.add(assistant_message)
                db.commit()
                
                yield "data: [DONE]\n\n"
                return
            
            # Collect assistant response
            assistant_content = ""
            
            # Stream response
            async for token in streaming_service.stream_chat_response(
                query=chat_request.message,
                context_chunks=chunks,
                language=conversation.language,
                chat_history=chat_history,
                temperature=chat_request.temperature,
                context_window=chat_request.context_window,
            ):
                assistant_content += token
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
            
            # Save assistant message
            assistant_message = Message(
                id=str(uuid.uuid4()),
                conversation_id=conversation.id,
                role=MessageRole.ASSISTANT,
                content=assistant_content,
            )
            db.add(assistant_message)
            db.commit()
            
            yield "data: [DONE]\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
        )
    else:
        # Standard response
        return await chat_service.chat(
            db=db,
            kb_id=kb_id,
            user_id=current_user.id,
            chat_request=chat_request,
        )


@router.put("/conversations/{conversation_id}")
async def update_conversation(
    conversation_id: str,
    conversation_update: ConversationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Update a conversation."""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="المحادثة غير موجودة",
        )
    
    if conversation_update.title is not None:
        conversation.title = conversation_update.title
    
    db.commit()
    db.refresh(conversation)
    
    return ConversationResponse.model_validate(conversation)


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Delete a conversation and all its messages."""
    await chat_service.delete_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )
    return {"message": "Conversation deleted successfully"}
