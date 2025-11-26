import os
from typing import Optional

from pydantic import field_validator, ValidationInfo
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings managed by Pydantic.
    Reads from environment variables and .env file.
    """
    ENVIRONMENT: str = "dev"
    
    # Database connection
    # Allow full URL or individual components
    DATABASE_URL: Optional[str] = None
    
    POSTGRES_USER: Optional[str] = None
    POSTGRES_PASSWORD: Optional[str] = None
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: str = "5432"
    POSTGRES_DB: str = "fin_rag_agent"

    VECTOR_DB_URL: Optional[str] = None
    SCRAPER_CONCURRENCY: int = 10
    LOG_LEVEL: str = "INFO"
    
    # Phase 2 settings
    DEMO_FINANCE_NEWS_URL: Optional[str] = None
    RAW_DATA_DIR: str = "data/raw"

    # Phase 3 settings
    DB_ECHO: bool = False

    # Phase 4: RAG settings
    VECTOR_DB_DIR: str = "data/vector_store"
    EMBEDDING_MODEL: Optional[str] = None
    EMBEDDING_API_KEY: Optional[str] = None
    EMBEDDING_API_BASE_URL: Optional[str] = None
    RAG_MAX_CONTEXT_ITEMS: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @field_validator("DATABASE_URL", mode="before")
    def assemble_db_url(cls, v: Optional[str], info: ValidationInfo) -> str:
        if isinstance(v, str) and v:
            return v
        
        # Fallback to assembling from components
        # We need to access the other values. Since this validator runs before, 
        # we might need to rely on the values being in the environment or 'info.data' (if mode='after').
        # Let's switch to mode='after' to access other fields.
        return v

    @field_validator("DATABASE_URL", mode="after")
    def assemble_db_url_after(cls, v: Optional[str], info: ValidationInfo) -> str:
        if isinstance(v, str) and v:
            return v
        
        values = info.data
        user = values.get("POSTGRES_USER") or "postgres"
        password = values.get("POSTGRES_PASSWORD") or "password"
        host = values.get("POSTGRES_HOST") or "localhost"
        port = values.get("POSTGRES_PORT") or "5432"
        db = values.get("POSTGRES_DB") or "fin_rag_agent"
        
        return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}"


# Create a global settings instance
try:
    settings = Settings()
except Exception as e:
    print(f"Warning: Could not load settings. Ensure .env file exists or env vars are set. Error: {e}")
    raise e
