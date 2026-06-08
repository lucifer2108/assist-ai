"""ASSIST OS v4.0.0 — Configuration Management"""
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings from environment variables and .env file"""

    # Core
    DATABASE_URL: str = "sqlite:///./assist_os.db"
    REDIS_URL: str = "redis://localhost:6379"
    AUTH_JWT_SECRET: str = "change-me-to-a-long-random-secret-min-32-chars"
    ENVIRONMENT: str = "local"
    APP_VERSION: str = "4.0.0"

    # API
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8001",
        "http://localhost:8000",
    ]

    # Ollama
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "mistral"
    EMBED_MODEL: str = "nomic-embed-text"

    # Cloud LLM Providers
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"
    GITHUB_TOKEN: str = ""
    GITHUB_MODEL: str = "gpt-4o"
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "meta-llama/llama-3.2-3b-instruct:free"
    HF_API_KEY: str = ""
    HF_EMBED_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Memory
    CHROMA_PATH: str = "./chroma_data"
    TRAINING_DIR: str = "./training_data"
    MODEL_OUTPUT_DIR: str = "./fine_tuned_models"

    # External Agents
    DEVIKA_URL: str = ""
    OPENHANDS_URL: str = ""
    OPENDAN_URL: str = ""

    # Connectors
    GITHUB_ACCESS_TOKEN: str = ""
    GOOGLE_CREDENTIALS_JSON: str = ""

    # Monitoring
    PROMETHEUS_ENABLED: bool = True
    TELEMETRY_INTERVAL: float = 2.0
    OTEL_ENABLED: bool = False
    OTEL_EXPORTER_URL: str = "http://localhost:4317"

    # Security
    SECURE_COOKIES: bool = False
    ALLOW_ORIGINS_REGEX: str = ".*"

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
