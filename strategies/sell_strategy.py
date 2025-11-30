from typing import Optional

from config.instruments import EMA_FAST, EMA_MEDIUM, EMA_SLOW
from strategies.ema_calculator import EMACalculator
from models.market_data import Candle, EMAData
from utils.logger import logger


class SellStrategy:
    """
    Sell Strategy Logic:
    - First Entry: 222 EMA crosses above 77 EMA → SELL
    - Exit: 33 EMA crosses above 77 EMA
    - Subsequent Entry: 77 EMA crosses below 33 EMA
    - Exit: 33 EMA crosses above 77 EMA
    """
    
    def __init__(self, instrument: str):
        self.instrument = instrument
        self.ema_calc = EMACalculator()
        self.first_trade_done = False
        self.in_position = False
        
    def process_candle(self, candle: Candle) -> Optional[str]:
        """
        Process new candle and return signal: 'SELL', 'BUY' (exit), or None
        """
        self.ema_calc.add_candle(candle)
        
        ema_data = self.ema_calc.get_ema_data()
        if not ema_data:
            return None
        
        signal = None
        
        # First trade of the day
        if not self.first_trade_done:
            if self.ema_calc.is_crossover(EMA_SLOW, EMA_MEDIUM):
                logger.info(
                    f"{self.instrument} SELL Strategy: First entry - "
                    f"222 EMA crossed above 77 EMA"
                )
                signal = "SELL"
                self.first_trade_done = True
                self.in_position = True
        
        # Exit condition (applies to both first and subsequent trades)
        elif self.in_position:
            if self.ema_calc.is_crossover(EMA_FAST, EMA_MEDIUM):
                logger.info(
                    f"{self.instrument} SELL Strategy: Exit - "
                    f"33 EMA crossed above 77 EMA"
                )
                signal = "BUY"  # Exit short by buying
                self.in_position = False
        
        # Subsequent entries
        else:
            # 77 crosses below 33
            if self.ema_calc.is_crossunder(EMA_MEDIUM, EMA_FAST):
                logger.info(
                    f"{self.instrument} SELL Strategy: Re-entry - "
                    f"77 EMA crossed below 33 EMA"
                )
                signal = "SELL"
                self.in_position = True
        
        if signal:
            logger.info(
                f"{self.instrument} EMAs: 33={ema_data.ema_33:.2f}, "
                f"77={ema_data.ema_77:.2f}, 222={ema_data.ema_222:.2f}"
            )
        
        return signal
    
    def reset_daily(self):
        """Reset strategy for new day"""
        self.first_trade_done = False
        self.in_position = False
        self.ema_calc.reset()
        logger.info(f"{self.instrument} Sell strategy reset for new day")