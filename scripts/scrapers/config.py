"""
Configuration management for the scraping stack
"""
import os
from typing import Optional
from pydantic import ConfigDict, Field
from pydantic_settings import BaseSettings


class ScrapingConfig(BaseSettings):
    """Configuration for scraping stack"""

    # LLM Configuration
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434")
    OLLAMA_MODEL: str = Field(default="llama2")
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = Field(default="gpt-4")

    # Scraping Configuration
    DEFAULT_TIMEOUT: int = Field(default=30)
    MAX_RETRIES: int = Field(default=3)
    REQUEST_DELAY: float = Field(default=1.0)

    # Cache Configuration
    CACHE_DIR: str = Field(default="./cache")
    CACHE_TTL: int = Field(default=3600)  # 1 hour

    # Monitoring
    SENTRY_DSN: Optional[str] = None
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_CHAT_ID: Optional[str] = None

    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=False
    )


# Global configuration instance
config = ScrapingConfig()