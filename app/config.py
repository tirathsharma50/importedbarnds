import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "Imported Brands API & Management Dashboard"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Database Settings
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3309
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "myfirstcollection"
    
    # JWT Authentication
    SECRET_KEY: str = "supersecret_brand_api_jwt_key_2026_dev_mvp_xyz"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # Default Super Admin Seed
    SUPER_ADMIN_USERNAME: str = "superadmin"
    SUPER_ADMIN_EMAIL: str = "superadmin@importedbrands.local"
    SUPER_ADMIN_PASSWORD: str = "SuperAdmin@2026"
    SUPER_ADMIN_FULL_NAME: str = "Master Super Admin"
    
    model_config = SettingsConfigDict(env_file=".env", extra="allow")

    @property
    def DATABASE_URL(self) -> str:
        # Construct pymysql connection string
        if self.DB_PASSWORD:
            auth = f"{self.DB_USER}:{self.DB_PASSWORD}"
        else:
            auth = f"{self.DB_USER}"
        return f"mysql+pymysql://{auth}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"

settings = Settings()
