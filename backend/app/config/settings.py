"""
Application settings and configuration
"""
from pydantic import ConfigDict, model_validator
from pydantic_settings import BaseSettings
from typing import Literal, Optional
import json


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./mto360-dev.sqlite3"
    DATABASE_NAME: Optional[str] = None
    DATABASE_USER: Optional[str] = None
    DATABASE_PASSWORD: Optional[str] = None
    DATABASE_HOST: Optional[str] = None
    DATABASE_PORT: Optional[str] = None
    
    # Security
    SECRET_KEY: str = "development-only-secret"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REFRESH_COOKIE_NAME: str = "mto360_refresh"
    COOKIE_SECURE: bool = True

    # External identity (optional; local invitation authentication remains available)
    OIDC_ENABLED: bool = False
    OIDC_PUBLIC_URL: Optional[str] = None
    OIDC_ISSUER: Optional[str] = None
    OIDC_JWKS_URL: Optional[str] = None
    OIDC_AUDIENCE: str = "mto360-api"
    OIDC_REALM: str = "mto360"
    OIDC_CLIENT_ID: str = "mto360-web"
    OIDC_AUTO_PROVISION: bool = True
    OIDC_SYNC_ROLES: bool = True
    OIDC_GROUP_ROLE_MAP: str = (
        '{"/Administrators":"Administrator","/Executives":"Executive",'
        '"/Sales":"Sales","/Sales Managers":"Sales Manager",'
        '"/Planners":"Planner","/Production Managers":"Production Manager",'
        '"/Operators":"Operator","/Quality":"Quality",'
        '"/Procurement":"Procurement Manager","/Finance":"Finance Manager"}'
    )

    # S3-compatible document storage (MinIO in the simple VPS topology)
    OBJECT_STORAGE_ENABLED: bool = False
    OBJECT_STORAGE_ENDPOINT: Optional[str] = None
    OBJECT_STORAGE_REGION: str = "us-east-1"
    OBJECT_STORAGE_BUCKET: str = "mto360-documents"
    OBJECT_STORAGE_ACCESS_KEY: Optional[str] = None
    OBJECT_STORAGE_SECRET_KEY: Optional[str] = None
    OBJECT_STORAGE_SECURE: bool = False
    OBJECT_STORAGE_PRESIGN_SECONDS: int = 900
    OBJECT_STORAGE_MAX_BYTES: int = 25 * 1024 * 1024
    
    # CORS - can be a comma-separated string or list
    CORS_ORIGINS: str | list[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Mailgun (for email notifications)
    MAILGUN_API_KEY: Optional[str] = None
    MAILGUN_DOMAIN: Optional[str] = None
    
    # Application
    APP_MODE: Literal["development", "production", "demo", "test"] = "development"
    DEBUG: bool = True
    ENABLE_DOCS: bool = False
    ENABLE_REGISTRATION: bool = False
    LOGIN_RATE_LIMIT_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 60
    TIMEZONE: str = "Asia/Colombo"

    model_config = ConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    @model_validator(mode="after")
    def validate_externally_reachable_mode(self):
        if self.APP_MODE in {"production", "demo"}:
            if len(self.SECRET_KEY) < 64 or self.SECRET_KEY == "development-only-secret":
                raise ValueError("Production and demo SECRET_KEY values must be at least 64 characters")
            origins = [self.CORS_ORIGINS] if isinstance(self.CORS_ORIGINS, str) else self.CORS_ORIGINS
            origins = [item.strip() for value in origins for item in value.split(",")]
            if not origins or any(origin == "*" or not origin.startswith("https://") for origin in origins):
                raise ValueError("Production and demo CORS_ORIGINS must contain exact HTTPS origins")
            if self.ENABLE_DOCS or self.ENABLE_REGISTRATION:
                raise ValueError("Docs and self-registration must remain disabled outside development")
        if self.OIDC_ENABLED:
            required_oidc = {
                "OIDC_PUBLIC_URL": self.OIDC_PUBLIC_URL,
                "OIDC_ISSUER": self.OIDC_ISSUER,
                "OIDC_JWKS_URL": self.OIDC_JWKS_URL,
            }
            missing = [name for name, value in required_oidc.items() if not value]
            if missing:
                raise ValueError(f"OIDC is enabled but these settings are missing: {', '.join(missing)}")
            try:
                mapping = json.loads(self.OIDC_GROUP_ROLE_MAP)
            except json.JSONDecodeError as exc:
                raise ValueError("OIDC_GROUP_ROLE_MAP must be valid JSON") from exc
            if not isinstance(mapping, dict) or not all(
                isinstance(key, str) and isinstance(value, str) for key, value in mapping.items()
            ):
                raise ValueError("OIDC_GROUP_ROLE_MAP must be a JSON object of group-to-role strings")
        if self.OBJECT_STORAGE_ENABLED:
            required_storage = {
                "OBJECT_STORAGE_ENDPOINT": self.OBJECT_STORAGE_ENDPOINT,
                "OBJECT_STORAGE_ACCESS_KEY": self.OBJECT_STORAGE_ACCESS_KEY,
                "OBJECT_STORAGE_SECRET_KEY": self.OBJECT_STORAGE_SECRET_KEY,
            }
            missing = [name for name, value in required_storage.items() if not value]
            if missing:
                raise ValueError(f"Object storage is enabled but these settings are missing: {', '.join(missing)}")
            if self.OBJECT_STORAGE_PRESIGN_SECONDS < 60 or self.OBJECT_STORAGE_PRESIGN_SECONDS > 3600:
                raise ValueError("OBJECT_STORAGE_PRESIGN_SECONDS must be between 60 and 3600")
            if self.OBJECT_STORAGE_MAX_BYTES < 1:
                raise ValueError("OBJECT_STORAGE_MAX_BYTES must be positive")
        return self

    @property
    def is_production(self) -> bool:
        return self.APP_MODE == "production"

    @property
    def is_demo(self) -> bool:
        return self.APP_MODE == "demo"

    @property
    def oidc_group_role_map(self) -> dict[str, str]:
        return json.loads(self.OIDC_GROUP_ROLE_MAP)
        
    def get_database_url(self) -> str:
        """Build database URL from components if not directly provided"""
        if self.DATABASE_URL.startswith("postgresql+asyncpg://"):
            return self.DATABASE_URL
        if all([self.DATABASE_NAME, self.DATABASE_USER, self.DATABASE_PASSWORD, self.DATABASE_HOST]):
            port = self.DATABASE_PORT or "5432"
            return f"postgresql+asyncpg://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}@{self.DATABASE_HOST}:{port}/{self.DATABASE_NAME}"
        return self.DATABASE_URL


settings = Settings()

