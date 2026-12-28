from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    # Database
    DATABASE_URL: str
    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str

    # Redis
    REDIS_URL: str

    # Pinecone
    PINECONE_API_KEY: str = Field(
        validation_alias=AliasChoices("PINECONE_API_KEY", "PINOCONE_API_KEY")
    )
    PINECONE_INDEX: str = Field(
        validation_alias=AliasChoices("PINECONE_INDEX", "PINOCONE_INDEX")
    )
    PINECONE_CLOUD: str
    PINECONE_REGION: str

    # Gemini
    GEMINI_API_KEY: str
    GEMINI_API_KEY_2: str = ""
    MODEL_NAME: str = "gemini-3.5-flash-lite"
    FALLBACK_MODEL_NAME: str = "gemini-2.5-flash-lite"
    EMBEDDING_MODEL: str = "models/gemini-embedding-2"

    # LangSmith
    LANGSMITH_TRACING: bool = False
    LANGSMITH_ENDPOINT: str
    LANGSMITH_API_KEY: str
    LANGSMITH_AGENT_ID: str
    LANGSMITH_AGENT_ENVIRONMENT: str
    LANGSMITH_PROJECT: str = "shoply-customer-support"

    @property
    def POSTGRES_URL(self) -> str:
        password = quote_plus(self.DB_PASSWORD)
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{password}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
