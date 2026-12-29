from functools import lru_cache
import logging
from pathlib import Path
from urllib.parse import quote_plus
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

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
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8000",
    ]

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
    REDIS_HOST: str
    REDIS_PORT: int

    def REDIS_URL(self, db: int = 0) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{db}"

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
    sec = SecuritySettings()  # type: ignore[call-arg]
    if len(sec.JWT_SECRET.encode("utf-8")) < 32:
        logger.warning(
            "JWT_SECRET is shorter than 32 bytes (%d bytes). "
            "Use a strong 32+ byte secret (e.g. `openssl rand -hex 32`) for production.",
            len(sec.JWT_SECRET.encode("utf-8")),
        )
    return sec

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


class AdminSettings(BaseSettings):
    ADMIN_NAME: str = "Store Admin"
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""

    model_config = BASE_CONFIG


admin_settings = AdminSettings()


class GoogleAuthSettings(BaseSettings):
    GOOGLE_CLIENT_ID: str = ""

    model_config = BASE_CONFIG


google_auth_settings = GoogleAuthSettings()


db_settings = get_settings()
settings = db_settings
securitySettings = get_security_settings()