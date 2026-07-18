import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    DATABASE_URL: str = Field("postgresql://taxpilot:taxpilot_secret@localhost:5432/taxpilot_db")
    QDRANT_URL: str = Field("http://localhost:6333")
    QDRANT_COLLECTION_NAME: str = Field("gst_law_chunks")
    REDIS_URL: str = Field("redis://localhost:6379/0")
    
    ANTHROPIC_API_KEY: str = Field("mock_key_for_testing")
    ANTHROPIC_MODEL: str = Field("claude-3-5-sonnet-20241022")
    
    EMBEDDING_MODEL_NAME: str = Field("BAAI/bge-small-en-v1.5")
    RERANKER_MODEL_NAME: str = Field("BAAI/bge-reranker-base")
    
    TESTING: bool = Field(True)
    LOG_LEVEL: str = Field("INFO")
    
    TOP_K_BM25: int = Field(10)
    TOP_K_VECTOR: int = Field(10)
    TOP_K_FINAL: int = Field(5)
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
