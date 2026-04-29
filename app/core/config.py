import base64
import hashlib

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Meeting Assistant Flow"
    app_env: str = "development"
    database_url: str = "sqlite+pysqlite:///./meeting_assistant.db"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"
    integration_token_encryption_key: str = ""
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "deepseek/deepseek-chat-v3-0324:free"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = ""
    google_refresh_token: str = ""
    slack_bot_token: str = ""
    slack_webhook_url: str = ""
    port: int = 8000

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def integration_encryption_key(self) -> str:
        if self.integration_token_encryption_key:
            return self.integration_token_encryption_key
        # Deterministic local fallback for non-production use.
        digest = hashlib.sha256(self.jwt_secret.encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest).decode("utf-8")


settings = Settings()
