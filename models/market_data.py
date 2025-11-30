from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class Candle(BaseModel):
    """OHLC Candle data"""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: Optional[int] = 0
    
    @property
    def ohlc4(self) -> float:
        """Calculate (O+H+L+C)/4 for EMA"""
        return (self.open + self.high + self.low + self.close) / 4


class TickData(BaseModel):
    """Real-time tick data from WebSocket"""
    instrument_token: str
    last_price: float
    timestamp: datetime
    volume: Optional[int] = None
    oi: Optional[int] = None


class OptionChainData(BaseModel):
    """Option chain data for filtering"""
    strike_price: float
    call_premium: Optional[float] = None
    put_premium: Optional[float] = None
    call_instrument_token: Optional[str] = None
    put_instrument_token: Optional[str] = None
    expiry: str
    
    
class EMAData(BaseModel):
    """EMA calculation result"""
    ema_33: float
    ema_77: float
    ema_222: float
    timestamp: datetime