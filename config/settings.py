from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    # Upstox API
    UPSTOX_API_KEY: str
    UPSTOX_API_SECRET: str
    UPSTOX_REDIRECT_URI: str = "http://localhost:8000/callback"
    UPSTOX_ACCOUNT_ID: str = "SDT419"
    
    # Application
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # Redis
    REDIS_URL: Optional[str] = None
    
    # Token Storage
    TOKEN_FILE_PATH: str = "./tokens/access_token.json"
    
    # Upstox API Endpoints
    UPSTOX_BASE_URL: str = "https://api.upstox.com/v2"
    UPSTOX_LOGIN_URL: str = "https://api.upstox.com/v2/login/authorization/dialog"
    UPSTOX_TOKEN_URL: str = "https://api.upstox.com/v2/login/authorization/token"
    UPSTOX_WEBSOCKET_URL: str = "wss://api.upstox.com/v2/feed/market-data-feed"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

# Ensure token directory exists
Path(settings.TOKEN_FILE_PATH).parent.mkdir(parents=True, exist_ok=True)