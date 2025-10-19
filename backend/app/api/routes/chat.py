"""
Chat API routes
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from app.services.chatbot import ChatbotService

router = APIRouter()


class ChatMessage(BaseModel):
    message: str
    user_id: Optional[str] = None
    school_code: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    timestamp: str


@router.post("/message", response_model=ChatResponse)
async def send_message(message: ChatMessage):
    """Send a message to the chatbot"""
    try:
        chatbot = ChatbotService()
        response = await chatbot.process_message(
            message.message,
            user_id=message.user_id,
            school_code=message.school_code
        )
        return ChatResponse(
            response=response["text"],
            timestamp=response["timestamp"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{user_id}")
async def get_chat_history(user_id: str, limit: int = 50):
    """Get chat history for a user"""
    try:
        chatbot = ChatbotService()
        history = await chatbot.get_chat_history(user_id, limit)
        return {"history": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))