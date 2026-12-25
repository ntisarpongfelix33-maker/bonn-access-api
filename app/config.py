"""Settings, read from environment variables so no secrets live in the code."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Overridden by DATABASE_URL in Docker Compose, Kubernetes and CI.
    database_url: str = "postgresql://bonn:bonn@localhost:5432/bonn"


settings = Settings()
