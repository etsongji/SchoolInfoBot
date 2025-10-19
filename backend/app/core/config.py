"""
Core configuration management for SchoolInfoBot
Supports multiple environments with secure defaults
"""
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import field_validator
import os


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "SchoolInfoBot"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/schoolinfobot"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_EXPIRE_TIME: int = 3600  # 1 hour
    
    # Security
    JWT_SECRET_KEY: str = "your-super-secret-jwt-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]
    
    # External APIs
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-1106-preview"
    OPENAI_MAX_TOKENS: int = 2000
    
    # NEIS (National Education Information System) API
    NEIS_API_KEY: str = ""
    NEIS_BASE_URL: str = "https://open.neis.go.kr/hub"
    NEIS_TIMEOUT: int = 10
    NEIS_RETRY_COUNT: int = 3
    
    # Default School Settings
    DEFAULT_SCHOOL_CODE: str = "7091234"
    DEFAULT_OFFICE_CODE: str = "B10"
    
    # Rate Limiting
    RATE_LIMIT_CHATBOT: str = "30/minute"
    RATE_LIMIT_API: str = "100/minute"
    
    # Background Tasks
    ENABLE_BACKGROUND_TASKS: bool = True
    SCHEDULE_UPDATE_TIME: str = "02:00"  # 2 AM
    MEAL_UPDATE_TIME: str = "06:00"      # 6 AM
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # File Upload
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: List[str] = ["image/jpeg", "image/png", "image/gif"]
    
    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def validate_database_url(cls, v):
        if not v:
            raise ValueError("DATABASE_URL must be provided")
        return v
    
    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret(cls, v, info):
        if hasattr(info, 'data') and info.data.get("ENVIRONMENT") == "production" and v == "your-super-secret-jwt-key-change-in-production":
            raise ValueError("JWT_SECRET_KEY must be changed in production")
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """
    Get application settings
    Can be overridden for testing
    """
    return settings