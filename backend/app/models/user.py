"""
User model for student authentication and profiles
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    
    # Student Information
    school_code = Column(String(20), nullable=True)
    school_name = Column(String(100), nullable=True)
    grade = Column(Integer, nullable=True)  # 학년
    class_number = Column(Integer, nullable=True)  # 반
    student_number = Column(Integer, nullable=True)  # 번호
    
    # Profile
    full_name = Column(String(50), nullable=True)
    profile_image_url = Column(String(255), nullable=True)
    
    # Preferences
    notification_enabled = Column(Boolean, default=True)
    dark_mode = Column(Boolean, default=False)
    language = Column(String(5), default="ko")
    
    # Status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    bookmarks = relationship("Bookmark", back_populates="user", cascade="all, delete-orphan")
    analytics = relationship("Analytics", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(username='{self.username}', school='{self.school_name}', grade={self.grade})>"
    
    @property
    def display_name(self):
        """Get display name for user"""
        if self.full_name:
            return self.full_name
        return self.username
    
    @property
    def student_info(self):
        """Get formatted student information"""
        if self.grade and self.class_number:
            return f"{self.grade}학년 {self.class_number}반"
        return "정보 없음"


class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    session_token = Column(String(255), unique=True, nullable=False)
    device_info = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 support
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    last_accessed = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<UserSession(user_id={self.user_id}, active={self.is_active})>"