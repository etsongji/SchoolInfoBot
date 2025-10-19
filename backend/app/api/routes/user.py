"""
User API routes
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class UserCreate(BaseModel):
    username: str
    school_code: Optional[str] = None
    grade: Optional[int] = None
    class_number: Optional[int] = None


class UserResponse(BaseModel):
    id: str
    username: str
    school_code: Optional[str]
    grade: Optional[int]
    class_number: Optional[int]


@router.post("/register", response_model=UserResponse)
async def register_user(user: UserCreate):
    """Register a new user"""
    try:
        # Mock implementation - replace with actual user service
        return UserResponse(
            id="mock_user_id",
            username=user.username,
            school_code=user.school_code,
            grade=user.grade,
            class_number=user.class_number
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: str):
    """Get user information"""
    try:
        # Mock implementation - replace with actual user service
        return UserResponse(
            id=user_id,
            username="mock_user",
            school_code="7091234",
            grade=1,
            class_number=1
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{user_id}")
async def update_user(user_id: str, user: UserCreate):
    """Update user information"""
    try:
        # Mock implementation - replace with actual user service
        return {"message": "User updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))