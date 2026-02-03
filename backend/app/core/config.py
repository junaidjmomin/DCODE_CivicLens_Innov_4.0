"""
CivicLens Configuration Settings

Centralized configuration management using Pydantic Settings.
"""

from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str = "sqlite+aiosqlite:///./civiclens_fallback.db"
    redis_url: str = "redis://localhost:6379"
    
    # Production PostgreSQL URL (for reference)
    production_database_url: str = "postgresql://neondb_owner:npg_MVL3Cqn5iQPr@ep-young-block-ahwiwizx-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    
    @property
    def async_database_url(self) -> str:
        """Convert PostgreSQL URL to asyncpg format and handle SSL parameters."""
        if self.database_url.startswith("postgresql://"):
            # Convert to asyncpg format and remove SSL parameters (handled in connect_args)
            url = self.database_url.replace("postgresql://", "postgresql+asyncpg://")
            # Remove SSL parameters from URL as they'll be handled in connect_args
            if "?" in url:
                url = url.split("?")[0]
            return url
        return self.database_url
    
    @property
    def is_postgresql(self) -> bool:
        """Check if using PostgreSQL database."""
        return "postgresql" in self.database_url
    
    @property
    def is_sqlite(self) -> bool:
        """Check if using SQLite database."""
        return "sqlite" in self.database_url
    
    # JWT Authentication
    jwt_secret_key: str = "super-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # AI Services
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    gemini_api_key: str = ""
    groq_api_key: str = ""
    huggingface_api_key: str = ""
    
    # Blockchain (Sepolia Testnet)
    sepolia_rpc_url: str = "https://eth-sepolia.g.alchemy.com/v2/demo"
    private_key: str = ""
    issue_lifecycle_contract: str = "0x6A6F039A9c332059533bcaD0cA08c1d7018f7b28"
    fund_release_contract: str = "0x98C83396ac9D8Af9F3551a2Ac229C3d2530C0d9A"
    audit_registry_contract: str = "0x4E3a67A24fE791a002b73CD7DF0af346cA52c082"
    
    # IPFS (Pinata)
    pinata_api_key: str = ""
    pinata_secret_key: str = ""
    ipfs_gateway: str = "https://gateway.pinata.cloud/ipfs/"
    
    # Mapbox
    mapbox_access_token: str = ""
    
    # Server
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"
    allowed_origins_str: str = "http://localhost:3000,http://localhost:19006"
    
    # Environment
    environment: str = "development"
    debug: bool = True
    
    @property
    def allowed_origins(self) -> List[str]:
        """Parse allowed origins from comma-separated string."""
        return [origin.strip() for origin in self.allowed_origins_str.split(",")]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
