from typing import Optional
from datetime import datetime

from config.instruments import EMA_FAST, EMA_MEDIUM, EMA_SLOW
from strategies.ema_calculator import EMACalculator
from models.market_data import Candle, EMAData
from utils.logger import logger


class BuyStrategy:
    """
    Buy Strategy Logic:
    - First Entry: 77 EMA crosses above 222 EMA → BUY
    - Exit: 77 EMA crosses below 33 EMA
    - Subsequent Entry: 33 EMA crosses above 77 EMA (when 222 below both)
    - Exit: 77 EMA crosses below 33 EMA
    """
    
    def __init__(self, instrument: str):
        self.instrument = instrument
        self.ema_calc = EMACalculator()
        self.first_trade_done = False
        self.in_position = False
        
    def process_candle(self, candle: Candle) -> Optional[str]:
        """
        Process new candle and return signal: 'BUY', 'SELL', or None
        """
        self.ema_calc.add_candle(candle)
        
        ema_data = self.ema_calc.get_ema_data()
        if not ema_data:
            return None
        
        signal = None
        
        # First trade of the day
        if not self.first_trade_done:
            if self.ema_calc.is_crossover(EMA_MEDIUM, EMA_SLOW):
                logger.info(
                    f"{self.instrument} BUY Strategy: First entry - "
                    f"77 EMA crossed above 222 EMA"
                )
                signal = "BUY"
                self.first_trade_done = True
                self.in_position = True
        
        # Exit condition (applies to both first and subsequent trades)
        elif self.in_position:
            if self.ema_calc.is_crossunder(EMA_MEDIUM, EMA_FAST):
                logger.info(
                    f"{self.instrument} BUY Strategy: Exit - "
                    f"77 EMA crossed below 33 EMA"
                )
                signal = "SELL"
                self.in_position = False
        
        # Subsequent entries
        else:
            # Check if 222 EMA is below both 33 and 77
            if (ema_data.ema_222 < ema_data.ema_33 and 
                ema_data.ema_222 < ema_data.ema_77):
                
                # 33 crosses above 77
                if self.ema_calc.is_crossover(EMA_FAST, EMA_MEDIUM):
                    logger.info(
                        f"{self.instrument} BUY Strategy: Re-entry - "
                        f"33 EMA crossed above 77 EMA (222 below both)"
                    )
                    signal = "BUY"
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
        logger.info(f"{self.instrument} Buy strategy reset for new day")