"""Configuration management using pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="OCR_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # OCR settings
    max_concurrency: int = 2
    request_timeout: float = 30.0

    # Image settings
    max_image_size: int = 10 * 1024 * 1024  # 10MB
    allowed_content_types: list[str] = [
        "image/png",
        "image/jpeg",
        "image/jpg",
        "image/bmp",
        "image/webp",
        "image/tiff",
    ]

    # URL fetch settings
    url_fetch_timeout: float = 10.0


settings = Settings()
