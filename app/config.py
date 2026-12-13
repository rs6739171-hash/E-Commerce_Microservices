from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
BASE_CONFIG = model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )


class Settings(BaseSettings):
    model_config = BASE_CONFIG

    DATABASE_URL: str
    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str

    @property
    def POSTGRES_URL(self) -> str:
        # postgresql + asyncpg driver (uv add asyncpg)
        password = quote_plus(self.DB_PASSWORD)
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{password}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

class SecuritySettings(BaseSettings):
    JWT_SECRET:str
    JWT_ALGORITHM:str

    model_config = BASE_CONFIG


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

@lru_cache
def get_security_settings()->SecuritySettings:
    return SecuritySettings()  # type: ignore[call-arg]


db_settings = get_settings()
settings = db_settings
securitySettings = get_security_settings()