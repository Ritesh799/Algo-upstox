from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import time
from config.instruments import Instrument, TradeDirection


class TimeframeConfig(str):
    """Allowed timeframes"""
    SEC_5 = "5s"
    SEC_15 = "15s"
    SEC_30 = "30s"
    MIN_1 = "1m"
    MIN_2 = "2m"
    MIN_4 = "4m"
    MIN_5 = "5m"


class InstrumentConfig(BaseModel):
    """Configuration for each trading instrument"""
    instrument: Instrument
    start_time: time = Field(..., description="Trading start time")
    end_time: time = Field(..., description="Trading end time")
    lot_size: int = Field(..., ge=1, le=1000, description="Number of lots")
    timeframe: str = Field(..., description="Candlestick timeframe")
    trade_direction: TradeDirection = Field(..., description="Buy/Sell/Both")
    enabled: bool = Field(default=True, description="Enable/disable trading")
    
    @validator('timeframe')
    def validate_timeframe(cls, v):
        allowed = ['5s', '15s', '30s', '1m', '2m', '4m', '5m']
        if v not in allowed:
            raise ValueError(f"Timeframe must be one of {allowed}")
        return v
    
    @validator('end_time')
    def validate_time_range(cls, v, values):
        if 'start_time' in values and v <= values['start_time']:
            raise ValueError("end_time must be after start_time")
        return v


class TradingConfig(BaseModel):
    """Complete trading configuration"""
    instruments: dict[Instrument, InstrumentConfig]
    
    class Config:
        use_enum_values = True


class TokenData(BaseModel):
    """Access token storage model"""
    access_token: str
    refresh_token: Optional[str] = None
    expires_at: Optional[float] = None
    token_type: str = "Bearer"