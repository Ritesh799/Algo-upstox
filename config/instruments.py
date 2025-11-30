from enum import Enum
from typing import Dict, Tuple


class Instrument(str, Enum):
    NIFTY50 = "NIFTY50"
    BANKNIFTY = "BANKNIFTY"
    SENSEX = "SENSEX"
    NATURALGAS = "NATURALGAS"


class TradeDirection(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    BOTH = "BOTH"


# Premium ranges for BUY strategy
BUY_PREMIUM_RANGES: Dict[Instrument, Tuple[float, float]] = {
    Instrument.NIFTY50: (70.0, 100.0),
    Instrument.SENSEX: (140.0, 180.0),
    Instrument.BANKNIFTY: (280.0, 320.0),
    Instrument.NATURALGAS: (5.0, 10.0),
}

# Premium ranges for SELL strategy
SELL_PREMIUM_RANGES: Dict[Instrument, Tuple[float, float]] = {
    Instrument.NIFTY50: (100.0, 140.0),
    Instrument.SENSEX: (180.0, 220.0),
    Instrument.BANKNIFTY: (320.0, 400.0),
    Instrument.NATURALGAS: (10.0, 15.0),
}

# Upstox instrument symbols mapping
UPSTOX_SYMBOLS: Dict[Instrument, str] = {
    Instrument.NIFTY50: "NSE_INDEX|Nifty 50",
    Instrument.BANKNIFTY: "NSE_INDEX|Nifty Bank",
    Instrument.SENSEX: "BSE_INDEX|SENSEX",
    Instrument.NATURALGAS: "MCX_FO|NATURALGAS",  # Adjust as per Upstox format
}

# EMA Periods
EMA_FAST = 33
EMA_MEDIUM = 77
EMA_SLOW = 222

# Order limits
MAX_LOTS_PER_ORDER = 50
ICEBERG_THRESHOLD = 50