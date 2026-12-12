import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Central application configuration."""

    environment: str
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_port: int
    postgres_db: str
    gemini_api_key: str | None
    jwt_secret_key: str | None
    match_threshold: float


def load_settings() -> Settings:
    """Load and validate application settings."""

    password = os.getenv("POSTGRES_PASSWORD")

    if not password:
        raise ValueError("POSTGRES_PASSWORD is missing from environment configuration")

    threshold = float(os.getenv("MATCH_THRESHOLD", "0.52"))

    if not 0 <= threshold <= 1:
        raise ValueError("MATCH_THRESHOLD must be between 0 and 1")

    return Settings(
        environment=os.getenv("APP_ENV", "development"),
        postgres_user=os.getenv("POSTGRES_USER", "postgres"),
        postgres_password=password,
        postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
        postgres_db=os.getenv("POSTGRES_DB", "ai_agent_network"),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        jwt_secret_key=os.getenv("JWT_SECRET_KEY"),
        match_threshold=threshold
    )


settings = load_settings()
