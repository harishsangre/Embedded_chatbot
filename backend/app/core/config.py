from functools import lru_cache
from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Agentic AI"
    environment: str = "development"
    frontend_url: str = "http://localhost:5173"
    public_app_url: str = "http://localhost:8000"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db: str = "agentic_ai"
    redis_url: str = "redis://redis:6379/0"
    use_celery: bool = False

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 30
    secure_cookies: bool = False

    google_client_id: str = ""
    google_client_secret: str = ""
    google_callback_url: str = "http://localhost:3000/v1/api/auth/google/callback"
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_embedding_dimensions: int = 768
    openai_api_key: str = ""
    pinecone_api_key: str = ""
    pinecone_index: str = ""

    aws_access_key: str = ""
    aws_secret_key: str = ""
    aws_bucket: str = "agentic-ai-pdfs"
    aws_region: str = "us-east-1"
    s3_endpoint_url: str | None = None

    max_pdf_bytes: int = 50 * 1024 * 1024
    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o"


@lru_cache
def get_settings() -> Settings:
    return Settings()
