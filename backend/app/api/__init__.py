"""
API routes module
"""

from fastapi import APIRouter
from app.api.routes import chat, school, meal, user

api_router = APIRouter()

# Include route modules
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(school.router, prefix="/school", tags=["school"])
api_router.include_router(meal.router, prefix="/meal", tags=["meal"])
api_router.include_router(user.router, prefix="/user", tags=["user"])