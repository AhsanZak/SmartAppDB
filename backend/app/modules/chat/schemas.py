"""
Chat Module - Pydantic Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from app.modules.chat.models import MessageRole


class MessageCreate(BaseModel):
    """Schema for creating a message."""
    content: str = Field(..., min_length=1, max_length=10000)


class MessageResponse(BaseModel):
    """Message response schema."""
    id: str
    role: MessageRole
    content: str
    sources: Optional[List[Dict[str, Any]]] = None
    extra_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationCreate(BaseModel):
    """Schema for creating a conversation."""
    knowledge_base_id: str
    title: Optional[str] = Field(None, max_length=255)
    language: str = Field(default="ar", pattern="^(ar|en)$")


class ConversationUpdate(BaseModel):
    """Schema for updating a conversation."""
    title: Optional[str] = Field(None, max_length=255)


class ConversationResponse(BaseModel):
    """Conversation response schema."""
    id: str
    knowledge_base_id: str
    user_id: str
    title: str
    language: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ConversationWithMessages(ConversationResponse):
    """Conversation with messages."""
    messages: List[MessageResponse] = []


class ChatRequest(BaseModel):
    """Chat request schema."""
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[str] = None
    stream: bool = False
    temperature: float = Field(default=0.6, ge=0.0, le=2.0)
    context_window: int = Field(default=4000, ge=1000, le=32000)


class ChatResponse(BaseModel):
    """Chat response schema."""
    conversation_id: str
    message: MessageResponse
    assistant_response: MessageResponse

