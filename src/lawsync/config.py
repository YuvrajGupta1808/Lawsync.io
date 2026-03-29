"""Application configuration via pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment / .env file."""

    gemini_api_key: str = ""
    google_credentials_json: str = ""
    database_url: str = "sqlite+aiosqlite:///./lawsync.db"
    target_counties: list[str] = [
        "san_francisco",
        "alameda",
        "contra_costa",
        "san_mateo",
        "santa_clara",
    ]
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
