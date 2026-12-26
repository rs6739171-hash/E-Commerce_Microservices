from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
BASE_CONFIG = model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

class AppDettings(BaseSettings):
    model_config = BASE_CONFIG

    APP_NAME : str = "Shoply"
    APP_DOMAIN : str = "localhost:8000"

_app_settings = AppDettings()
app_settings = _app_settings


class Settings(BaseSettings):
    model_config = BASE_CONFIG

    DATABASE_URL: str
    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    REDIS_URL: str

    @field_validator("REDIS_URL")
    @classmethod
    def normalize_redis_url(cls, value: str) -> str:
        cleaned = value.strip()
        if cleaned.startswith("redis-cli -u "):
            cleaned = cleaned.removeprefix("redis-cli -u ").strip()
        return cleaned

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

class NotificationSettings(BaseSettings):
    MAIL_USERNAME: str
    MAIL_PASSWORD: str
    MAIL_FROM: str
    MAIL_PORT: int
    MAIL_SERVER: str
    MAIL_FROM_NAME: str
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    USE_CREDENTIALS: bool = True
    VALIDATE_CERTS: bool = True

    model_config = BASE_CONFIG


notification_settings = NotificationSettings()


db_settings = get_settings()
settings = db_settings
securitySettings = get_security_settings()