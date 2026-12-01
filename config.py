"""Application configuration, loaded from the environment or a local .env."""

from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = Field(min_length=1)
    webhook_url: str
    webhook_secret: str = Field(min_length=1, max_length=256, pattern=r"^[A-Za-z0-9_-]+$")
    openai_api_key: str = ""  # Reserved; the AI integration is deliberately mocked.

    @field_validator("webhook_url")
    @classmethod
    def validate_public_base(cls, value: str) -> str:
        value = value.rstrip("/")
        parsed = urlsplit(value)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username
                or parsed.password or parsed.query or parsed.fragment or parsed.path):
            raise ValueError("WEBHOOK_URL must be an HTTPS origin without a path, query or fragment")
        return value

    @property
    def telegram_webhook_url(self) -> str:
        return f"{self.webhook_url}/telegram/webhook"
