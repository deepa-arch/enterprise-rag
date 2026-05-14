# config/settings.py
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # ── LLM Provider ──────────────────────────────────────────────────────────
    # Set to: "groq", "gemini", or "anthropic"
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq")

    # Groq (free tier: https://console.groq.com)
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = "llama-3.1-8b-instant"  # fast & free; options: llama3-70b-8192, mixtral-8x7b-32768

    # Google Gemini (free tier: https://aistudio.google.com)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # Anthropic Claude (https://console.anthropic.com)
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"

    # Vector Store
    CHROMA_PERSIST_DIR: str = "./data/vectorstore"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Search
    TOP_K_RESULTS: int = 5
    HYBRID_ALPHA: float = 0.7  # weight for semantic vs keyword

    # Security
    SECRET_KEY: str = "change-this-in-production-use-long-random-string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Data paths
    DATA_DIR: str = "./data"
    PDF_DIR: str = "./data/pdfs"
    CSV_DIR: str = "./data/csv"
    JSON_DIR: str = "./data/json"
    POLICIES_DIR: str = "./data/policies"

    # App
    APP_NAME: str = "Enterprise RAG Assistant"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
