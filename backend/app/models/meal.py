"""
Meal information models for school dining
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Date, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Meal(Base):
    __tablename__ = "meals"
    
    id = Column(Integer, primary_key=True, index=True)
    school_id = Column(Integer, ForeignKey("schools.id"), nullable=False, index=True)
    
    # Meal Information
    meal_date = Column(Date, nullable=False, index=True)
    meal_type = Column(String(20), nullable=False, index=True)  # 조식, 중식, 석식
    
    # Menu Details
    menu = Column(Text, nullable=False)  # 급식 메뉴
    calories = Column(String(50), nullable=True)  # 칼로리 정보
    nutrition = Column(Text, nullable=True)  # 영양 정보
    allergens = Column(JSON, nullable=True)  # 알레르기 정보 (JSON 배열)
    
    # Cost
    meal_cost = Column(String(20), nullable=True)  # 급식비
    
    # NEIS Integration
    neis_meal_id = Column(String(100), nullable=True, unique=True)
    neis_sync_date = Column(DateTime(timezone=True), nullable=True)
    
    # Additional Info
    origin_info = Column(Text, nullable=True)  # 원산지 정보
    special_notes = Column(Text, nullable=True)  # 특이사항
    
    # User Interaction
    rating_average = Column(String(10), nullable=True, default="0.0")  # 평점 평균
    rating_count = Column(Integer, default=0)  # 평점 개수
    
    # Status
    is_available = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    school = relationship("School", back_populates="meals")
    ratings = relationship("MealRating", back_populates="meal", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Meal(date='{self.meal_date}', type='{self.meal_type}', school_id={self.school_id})>"
    
    @property
    def menu_list(self):
        """Get menu as a list of items"""
        if not self.menu:
            return []
        return [item.strip() for item in self.menu.split(',') if item.strip()]
    
    @property
    def allergen_names(self):
        """Get allergen names as a readable string"""
        if not self.allergens:
            return "알레르기 정보 없음"
        return ", ".join(self.allergens)


class MealRating(Base):
    __tablename__ = "meal_ratings"
    
    id = Column(Integer, primary_key=True, index=True)
    meal_id = Column(Integer, ForeignKey("meals.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Rating Information
    rating = Column(Integer, nullable=False)  # 1-5 점수
    comment = Column(Text, nullable=True)  # 한줄평
    
    # Detailed Ratings (optional)
    taste_rating = Column(Integer, nullable=True)  # 맛
    portion_rating = Column(Integer, nullable=True)  # 양
    nutrition_rating = Column(Integer, nullable=True)  # 영양
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    meal = relationship("Meal", back_populates="ratings")
    user = relationship("User")
    
    def __repr__(self):
        return f"<MealRating(meal_id={self.meal_id}, user_id={self.user_id}, rating={self.rating})>"


class MealMenu(Base):
    __tablename__ = "meal_menus"
    
    id = Column(Integer, primary_key=True, index=True)
    meal_id = Column(Integer, ForeignKey("meals.id"), nullable=False, index=True)
    
    # Menu Item Details
    dish_name = Column(String(100), nullable=False)  # 요리명
    dish_category = Column(String(50), nullable=True)  # 카테고리 (주식, 국/찌개, 반찬 등)
    ingredients = Column(Text, nullable=True)  # 재료
    cooking_method = Column(String(100), nullable=True)  # 조리법
    
    # Nutritional Information
    calories_per_serving = Column(String(20), nullable=True)  # 1인분 칼로리
    protein = Column(String(20), nullable=True)  # 단백질
    carbohydrates = Column(String(20), nullable=True)  # 탄수화물
    fat = Column(String(20), nullable=True)  # 지방
    sodium = Column(String(20), nullable=True)  # 나트륨
    
    # Allergen Information
    allergens = Column(JSON, nullable=True)  # 알레르기 유발 요소
    
    # Origin Information
    origin_info = Column(JSON, nullable=True)  # 원산지 정보
    
    # Status
    is_available = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    meal = relationship("Meal")
    
    def __repr__(self):
        return f"<MealMenu(dish='{self.dish_name}', meal_id={self.meal_id})>"