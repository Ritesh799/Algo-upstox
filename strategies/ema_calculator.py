import pandas as pd
from typing import List, Optional
from collections import deque

from config.instruments import EMA_FAST, EMA_MEDIUM, EMA_SLOW
from models.market_data import Candle, EMAData
from utils.logger import logger


class EMACalculator:
    """Calculate EMA using (O+H+L+C)/4"""
    
    def __init__(self, max_candles: int = 500):
        self.max_candles = max_candles
        self.candles: deque[Candle] = deque(maxlen=max_candles)
        self._ema_fast: Optional[float] = None
        self._ema_medium: Optional[float] = None
        self._ema_slow: Optional[float] = None
        
    def add_candle(self, candle: Candle):
        """Add new candle and update EMAs"""
        self.candles.append(candle)
        self._calculate_emas()
    
    def _calculate_emas(self):
        """Calculate all three EMAs"""
        if len(self.candles) < EMA_SLOW:
            # Not enough data
            return
        
        # Extract OHLC4 values
        ohlc4_values = [c.ohlc4 for c in self.candles]
        
        # Convert to pandas Series for EMA calculation
        series = pd.Series(ohlc4_values)
        
        # Calculate EMAs
        self._ema_fast = series.ewm(span=EMA_FAST, adjust=False).mean().iloc[-1]
        self._ema_medium = series.ewm(span=EMA_MEDIUM, adjust=False).mean().iloc[-1]
        self._ema_slow = series.ewm(span=EMA_SLOW, adjust=False).mean().iloc[-1]
    
    def get_ema_data(self) -> Optional[EMAData]:
        """Get current EMA values"""
        if not all([self._ema_fast, self._ema_medium, self._ema_slow]):
            return None
        
        return EMAData(
            ema_33=self._ema_fast,
            ema_77=self._ema_medium,
            ema_222=self._ema_slow,
            timestamp=self.candles[-1].timestamp if self.candles else None
        )
    
    def is_crossover(self, fast_period: int, slow_period: int) -> bool:
        """
        Detect bullish crossover (fast crosses above slow)
        Returns True if crossover happened in last candle
        """
        if len(self.candles) < 2:
            return False
        
        # Get EMA values for current and previous candle
        ohlc4_values = [c.ohlc4 for c in self.candles]
        series = pd.Series(ohlc4_values)
        
        fast_ema = series.ewm(span=fast_period, adjust=False).mean()
        slow_ema = series.ewm(span=slow_period, adjust=False).mean()
        
        # Check crossover: was below, now above
        prev_fast = fast_ema.iloc[-2]
        prev_slow = slow_ema.iloc[-2]
        curr_fast = fast_ema.iloc[-1]
        curr_slow = slow_ema.iloc[-1]
        
        return prev_fast < prev_slow and curr_fast > curr_slow
    
    def is_crossunder(self, fast_period: int, slow_period: int) -> bool:
        """
        Detect bearish crossunder (fast crosses below slow)
        """
        if len(self.candles) < 2:
            return False
        
        ohlc4_values = [c.ohlc4 for c in self.candles]
        series = pd.Series(ohlc4_values)
        
        fast_ema = series.ewm(span=fast_period, adjust=False).mean()
        slow_ema = series.ewm(span=slow_period, adjust=False).mean()
        
        prev_fast = fast_ema.iloc[-2]
        prev_slow = slow_ema.iloc[-2]
        curr_fast = fast_ema.iloc[-1]
        curr_slow = slow_ema.iloc[-1]
        
        return prev_fast > prev_slow and curr_fast < curr_slow
    
    def reset(self):
        """Reset all data"""
        self.candles.clear()
        self._ema_fast = None
        self._ema_medium = None
        self._ema_slow = None
        logger.info("EMA calculator reset")