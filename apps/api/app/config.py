from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/lablens"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # MinIO
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "lablens-uploads"
    minio_secure: bool = False
    
    # Security
    secret_key: str = "dev-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    
    # AI
    ai_api_key: Optional[str] = None
    ai_base_url: str = "https://api.ai.it.ufl.edu"
    ai_model: str = "gpt-oss-120b"
    
    # Demo
    demo_mode: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
