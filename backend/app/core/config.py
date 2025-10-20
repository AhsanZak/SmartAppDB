"""
Application Configuration
"""
from typing import List
from pydantic_settings import BaseSettings
from pydantic import field_validator


class Settings(BaseSettings):
    """Application settings with validation."""
    
    # Database
    DATABASE_URL: str
    
    # JWT & Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Server
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "SmartMijharrDB"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "AI-Powered Knowledge Base System with RAG"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    CORS_ALLOW_CREDENTIALS: bool = True
    
    # Ollama - Default models (can be changed via UI)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama2"  # Default model
    OLLAMA_CHAT_MODEL: str = "llama2"  # Default chat model
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"  # Default embedding model
    OLLAMA_TIMEOUT: int = 300
    
    # Qdrant (Vector Database)
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334
    QDRANT_API_KEY: str = ""
    QDRANT_COLLECTION_PREFIX: str = "smartmijharr"
    
    # Sentence Transformers - Upgraded for Arabic Legal Content
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    # Alternative: "intfloat/multilingual-e5-large" (1024 dims) or "sentence-transformers/all-MiniLM-L6-v2" (384 dims)
    EMBEDDING_DIM: int = 768
    
    # Ollama Embedding Model (if using Ollama for embeddings)
    OLLAMA_EMBEDDING_MODEL: str = "bge-m3:latest"  # Best multilingual embedding model
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # File Upload - Support all formats that the system can process
    MAX_FILE_SIZE: int = 52428800  # 50MB
    MAX_FILES_PER_UPLOAD: int = 10
    ALLOWED_EXTENSIONS: str = "pdf,docx,doc,txt,md,rtf,pptx,ppt,xlsx,xls,json,csv,xml,html,htm,png,jpg,jpeg,tiff,bmp"
    UPLOAD_DIR: str = "./uploads"
    TEMP_DIR: str = "./temp"
    
    # RAG Configuration - Optimized for Legal Arabic Content
    CHUNK_SIZE: int = 1024  # Increased for legal documents (articles need more context)
    CHUNK_OVERLAP: int = 256  # Increased for better context preservation
    TOP_K_RETRIEVAL: int = 15  # Increased for comprehensive legal retrieval
    SIMILARITY_THRESHOLD: float = 0.25  # Lowered for legal content similarity
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    LOG_ROTATION: str = "10 MB"
    LOG_RETENTION: str = "30 days"
    
    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        return v
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v
    
    @property
    def allowed_extensions_list(self) -> List[str]:
        """Get list of allowed file extensions."""
        return [ext.strip().lower() for ext in self.ALLOWED_EXTENSIONS.split(',')]
    
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"
    
    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


settings = Settings()
