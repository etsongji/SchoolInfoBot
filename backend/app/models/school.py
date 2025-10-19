"""
School and academic information models
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Date, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class School(Base):
    __tablename__ = "schools"
    
    id = Column(Integer, primary_key=True, index=True)
    school_code = Column(String(20), unique=True, index=True, nullable=False)  # NEIS 학교코드
    office_code = Column(String(20), index=True, nullable=False)  # 교육청코드
    
    # Basic Information
    school_name = Column(String(100), nullable=False, index=True)
    school_type = Column(String(20), nullable=True)  # 초등학교, 중학교, 고등학교
    region = Column(String(50), nullable=True)  # 지역
    
    # Contact Information
    address = Column(Text, nullable=True)
    phone = Column(String(20), nullable=True)
    fax = Column(String(20), nullable=True)
    website = Column(String(255), nullable=True)
    
    # Additional Info
    principal_name = Column(String(50), nullable=True)  # 교장명
    established_date = Column(Date, nullable=True)  # 설립일
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    schedules = relationship("Schedule", back_populates="school", cascade="all, delete-orphan")
    meals = relationship("Meal", back_populates="school", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<School(name='{self.school_name}', code='{self.school_code}')>"


class Schedule(Base):
    __tablename__ = "schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    school_id = Column(Integer, ForeignKey("schools.id"), nullable=False, index=True)
    
    # Event Information
    event_name = Column(String(200), nullable=False)
    event_date = Column(Date, nullable=False, index=True)
    event_content = Column(Text, nullable=True)  # 상세 내용
    
    # Categorization
    category = Column(String(50), nullable=True, index=True)  # 시험, 행사, 방학, 창체 등
    grade_target = Column(String(20), nullable=True)  # 대상 학년 (전체, 1학년, 2학년 등)
    
    # NEIS Integration
    neis_event_id = Column(String(50), nullable=True, unique=True)
    neis_sync_date = Column(DateTime(timezone=True), nullable=True)
    
    # Status
    is_holiday = Column(Boolean, default=False)
    is_important = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    school = relationship("School", back_populates="schedules")
    
    def __repr__(self):
        return f"<Schedule(name='{self.event_name}', date='{self.event_date}')>"


class ExamSchedule(Base):
    __tablename__ = "exam_schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    school_id = Column(Integer, ForeignKey("schools.id"), nullable=False, index=True)
    
    # Exam Information
    exam_name = Column(String(100), nullable=False)  # 중간고사, 기말고사 등
    exam_type = Column(String(50), nullable=False)  # 정기고사, 수행평가 등
    grade = Column(Integer, nullable=False, index=True)  # 학년
    semester = Column(Integer, nullable=False)  # 학기
    
    # Schedule
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    
    # Subject Details (JSON format for flexibility)
    subjects_schedule = Column(Text, nullable=True)  # JSON: [{"subject": "국어", "date": "2024-05-15", "time": "1교시"}]
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    school = relationship("School")
    
    def __repr__(self):
        return f"<ExamSchedule(name='{self.exam_name}', grade={self.grade})>"


class Activity(Base):
    __tablename__ = "activities"
    
    id = Column(Integer, primary_key=True, index=True)
    school_id = Column(Integer, ForeignKey("schools.id"), nullable=False, index=True)
    
    # Activity Information
    activity_name = Column(String(200), nullable=False)
    activity_type = Column(String(50), nullable=True)  # 창체, 동아리, 체험활동 등
    description = Column(Text, nullable=True)
    
    # Schedule
    activity_date = Column(Date, nullable=False, index=True)
    start_time = Column(String(10), nullable=True)  # "14:00"
    end_time = Column(String(10), nullable=True)    # "16:00"
    location = Column(String(100), nullable=True)
    
    # Target
    grade_target = Column(String(20), nullable=True)  # 대상 학년
    class_target = Column(String(50), nullable=True)  # 대상 반
    max_participants = Column(Integer, nullable=True)
    
    # Instructor
    instructor_name = Column(String(50), nullable=True)
    instructor_contact = Column(String(100), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    registration_required = Column(Boolean, default=False)
    registration_deadline = Column(Date, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    school = relationship("School")
    
    def __repr__(self):
        return f"<Activity(name='{self.activity_name}', date='{self.activity_date}')>"