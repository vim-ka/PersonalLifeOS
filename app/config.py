from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./lifeos.db"
    SECRET_KEY_FILE: str = "secret.key"
    SAVE_DIRECTORY: str = "attachments"
    IMAP_TIMEOUT: int = 30
    MAX_ATTACHMENT_SIZE_MB: int = 50
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"
    SESSION_SECRET: str = "change-me-in-production-please"
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:9000/api/calendar/google/callback"
    SYNC_INTERVAL_MINUTES: int = 15
    ANTHROPIC_API_KEY: str = ""
    AI_ENABLED: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
