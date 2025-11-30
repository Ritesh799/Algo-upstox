from pydantic import BaseModel
from typing import Optional, Literal
from datetime import datetime
from enum import Enum


class OptionType(str, Enum):
    CALL = "CE"
    PUT = "PE"


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    PLACED = "PLACED"
    EXECUTED = "EXECUTED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class Position(BaseModel):
    """Active trading position"""
    instrument: str
    option_type: OptionType
    strike_price: float
    expiry: str
    instrument_token: str
    entry_price: float
    quantity: int
    side: OrderSide
    entry_time: datetime
    strategy_type: Literal["BUY", "SELL"]


class Trade(BaseModel):
    """Trade execution record"""
    id: str
    instrument: str
    option_type: OptionType
    strike_price: float
    order_side: OrderSide
    quantity: int
    price: float
    timestamp: datetime
    order_id: Optional[str] = None
    status: OrderStatus = OrderStatus.PENDING


class OrderRequest(BaseModel):
    """Order placement request"""
    instrument_token: str
    quantity: int
    side: OrderSide
    order_type: Literal["MARKET", "LIMIT"] = "MARKET"
    price: Optional[float] = None
    product: Literal["I", "D"] = "I"  # Intraday
    validity: Literal["DAY", "IOC"] = "DAY"