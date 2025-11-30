from typing import Optional, Tuple
from config.instruments import (
    Instrument, BUY_PREMIUM_RANGES, SELL_PREMIUM_RANGES
)
from models.market_data import OptionChainData
from models.trade_models import OptionType
from services.upstox_client import UpstoxClient
from utils.logger import logger
from utils.time_utils import get_next_expiry


class OptionChainService:
    """Service to filter and select options based on premium"""
    
    def __init__(self, upstox_client: UpstoxClient):
        self.upstox_client = upstox_client
    
    async def get_filtered_options(
        self,
        instrument: Instrument,
        strategy_type: str,
        underlying_symbol: str
    ) -> Tuple[Optional[OptionChainData], Optional[OptionChainData]]:
        """
        Get Call and Put options matching premium criteria
        Returns: (call_option, put_option)
        """
        
        # Get premium range based on strategy
        if strategy_type == "BUY":
            premium_range = BUY_PREMIUM_RANGES[instrument]
        else:
            premium_range = SELL_PREMIUM_RANGES[instrument]
        
        min_premium, max_premium = premium_range
        
        # Get next expiry
        expiry = get_next_expiry()
        
        # Fetch option chain
        try:
            chain_data = await self.upstox_client.get_option_chain(
                underlying_symbol, 
                expiry
            )
        except Exception as e:
            logger.error(f"Failed to fetch option chain: {e}")
            return None, None
        
        call_option = None
        put_option = None
        
        # Filter options by premium
        for option in chain_data:
            strike = option.get('strike_price')
            call_ltp = option.get('call_ltp', 0)
            put_ltp = option.get('put_ltp', 0)
            
            # Check CALL option
            if not call_option and min_premium <= call_ltp <= max_premium:
                call_option = OptionChainData(
                    strike_price=strike,
                    call_premium=call_ltp,
                    call_instrument_token=option.get('call_instrument_key'),
                    expiry=expiry
                )
                logger.info(
                    f"{instrument.value} CALL selected: Strike={strike}, "
                    f"Premium={call_ltp}"
                )
            
            # Check PUT option
            if not put_option and min_premium <= put_ltp <= max_premium:
                put_option = OptionChainData(
                    strike_price=strike,
                    put_premium=put_ltp,
                    put_instrument_token=option.get('put_instrument_key'),
                    expiry=expiry
                )
                logger.info(
                    f"{instrument.value} PUT selected: Strike={strike}, "
                    f"Premium={put_ltp}"
                )
            
            # Break if both found
            if call_option and put_option:
                break
        
        if not call_option:
            logger.warning(
                f"No CALL option found for {instrument.value} "
                f"in range {min_premium}-{max_premium}"
            )
        
        if not put_option:
            logger.warning(
                f"No PUT option found for {instrument.value} "
                f"in range {min_premium}-{max_premium}"
            )
        
        return call_option, put_option
    
    async def get_option_ltp(self, instrument_token: str) -> Optional[float]:
        """Get current LTP for an option"""
        try:
            return await self.upstox_client.get_ltp(instrument_token)
        except Exception as e:
            logger.error(f"Failed to get LTP for {instrument_token}: {e}")
            return None