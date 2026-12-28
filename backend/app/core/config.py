"""CivicLens settings. Local defaults contain no external service credentials."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./civiclens_fallback.db"
    redis_url: str = "redis://localhost:6379"

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    gemini_api_key: str = ""
    groq_api_key: str = ""
    huggingface_api_key: str = ""

    sepolia_rpc_url: str = "http://127.0.0.1:8545"
    private_key: str = ""
    issue_lifecycle_contract: str = ""
    fund_release_contract: str = ""
    audit_registry_contract: str = ""

    pinata_api_key: str = ""
    pinata_secret_key: str = ""
    ipfs_gateway: str = "https://gateway.pinata.cloud/ipfs/"
    mapbox_access_token: str = ""

    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"
    allowed_origins_str: str = "http://localhost:3000,http://localhost:5173"
    environment: str = "development"
    debug: bool = False

    @property
    def async_database_url(self) -> str:
        """Use asyncpg; SSL is configured in database.py, not URL parameters."""
        if self.database_url.startswith(("postgresql://", "postgres://")):
            url = self.database_url.replace("postgres://", "postgresql://", 1)
            return url.replace("postgresql://", "postgresql+asyncpg://", 1).split("?")[0]
        return self.database_url

    @property
    def is_postgresql(self) -> bool:
        return self.database_url.startswith(("postgresql", "postgres://"))

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def allowed_origins(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins_str.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
