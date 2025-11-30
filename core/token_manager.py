import json
import httpx
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config.settings import settings
from models.config_models import TokenData
from utils.logger import logger


class TokenManager:
    """Manages Upstox access token auto-refresh"""
    
    def __init__(self):
        self.token_file = Path(settings.TOKEN_FILE_PATH)
        self.scheduler = AsyncIOScheduler()
        self._token_data: Optional[TokenData] = None
        
    async def initialize(self):
        """Initialize token manager and schedule refresh"""
        await self.load_token()
        
        # Schedule daily token refresh at 8:00 AM IST
        self.scheduler.add_job(
            self.refresh_token,
            'cron',
            hour=8,
            minute=0,
            timezone='Asia/Kolkata'
        )
        self.scheduler.start()
        logger.info("Token manager initialized with auto-refresh")
    
    async def load_token(self) -> Optional[TokenData]:
        """Load token from file"""
        try:
            if self.token_file.exists():
                with open(self.token_file, 'r') as f:
                    data = json.load(f)
                    self._token_data = TokenData(**data)
                    logger.info("Access token loaded from file")
                    return self._token_data
        except Exception as e:
            logger.error(f"Error loading token: {e}")
        return None
    
    async def save_token(self, token_data: TokenData):
        """Save token to file"""
        try:
            self.token_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_file, 'w') as f:
                json.dump(token_data.dict(), f, indent=2)
            self._token_data = token_data
            logger.info("Access token saved successfully")
        except Exception as e:
            logger.error(f"Error saving token: {e}")
            raise
    
    async def get_access_token(self) -> str:
        """Get current access token"""
        if not self._token_data:
            await self.load_token()
        
        if not self._token_data:
            raise ValueError("No access token available. Please authenticate first.")
        
        return self._token_data.access_token
    
    async def exchange_code_for_token(self, auth_code: str) -> TokenData:
        """Exchange authorization code for access token"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.UPSTOX_TOKEN_URL,
                data={
                    'code': auth_code,
                    'client_id': settings.UPSTOX_API_KEY,
                    'client_secret': settings.UPSTOX_API_SECRET,
                    'redirect_uri': settings.UPSTOX_REDIRECT_URI,
                    'grant_type': 'authorization_code'
                },
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
            
            if response.status_code != 200:
                logger.error(f"Token exchange failed: {response.text}")
                raise ValueError(f"Token exchange failed: {response.status_code}")
            
            data = response.json()
            token_data = TokenData(
                access_token=data['access_token'],
                expires_at=datetime.now().timestamp() + data.get('expires_in', 86400)
            )
            
            await self.save_token(token_data)
            logger.info("Access token obtained and saved")
            return token_data
    
    async def refresh_token(self):
        """Refresh access token (manual re-auth required for Upstox)"""
        logger.warning("Upstox requires manual re-authentication. Please login again.")
        # Upstox doesn't support refresh tokens - requires new login daily
        # Implement notification mechanism here (email/SMS/webhook)
    
    def get_auth_url(self) -> str:
        """Generate Upstox authorization URL"""
        return (
            f"{settings.UPSTOX_LOGIN_URL}"
            f"?client_id={settings.UPSTOX_API_KEY}"
            f"&redirect_uri={settings.UPSTOX_REDIRECT_URI}"
            f"&response_type=code"
        )