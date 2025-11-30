import asyncio
from typing import Dict, Optional
from datetime import datetime

from config.instruments import Instrument, TradeDirection, UPSTOX_SYMBOLS
from models.config_models import InstrumentConfig
from models.trade_models import Position, OrderSide, OptionType
from models.market_data import Candle
from core.token_manager import TokenManager
from core.websocket_handler import WebSocketHandler
from core.order_manager import OrderManager
from services.upstox_client import UpstoxClient
from services.option_chain import OptionChainService
from strategies.buy_strategy import BuyStrategy
from strategies.sell_strategy import SellStrategy
from utils.logger import logger
from utils.time_utils import is_within_trading_window, is_market_open


class TradingEngine:
    """Main orchestrator for algorithmic trading"""
    
    def __init__(self):
        self.token_manager = TokenManager()
        self.upstox_client = UpstoxClient(self.token_manager)
        self.websocket_handler = WebSocketHandler(self.token_manager)
        self.order_manager = OrderManager(self.upstox_client)
        self.option_chain_service = OptionChainService(self.upstox_client)
        
        self.instrument_configs: Dict[Instrument, InstrumentConfig] = {}
        self.active_strategies: Dict[Instrument, Dict] = {}
        self.active_positions: Dict[Instrument, Dict] = {}
        self.running = False
        
    async def initialize(self):
        """Initialize engine and all services"""
        await self.token_manager.initialize()
        logger.info("Trading engine initialized")
    
    async def configure_instrument(self, config: InstrumentConfig):
        """Configure trading for an instrument"""
        self.instrument_configs[config.instrument] = config
        
        # Initialize strategies
        self.active_strategies[config.instrument] = {}
        
        if config.trade_direction in [TradeDirection.BUY, TradeDirection.BOTH]:
            self.active_strategies[config.instrument]['buy'] = BuyStrategy(
                config.instrument.value
            )
        
        if config.trade_direction in [TradeDirection.SELL, TradeDirection.BOTH]:
            self.active_strategies[config.instrument]['sell'] = SellStrategy(
                config.instrument.value
            )
        
        logger.info(
            f"Configured {config.instrument.value}: "
            f"{config.trade_direction.value} strategy, "
            f"{config.lot_size} lots, {config.timeframe} timeframe"
        )
    
    async def start_trading(self):
        """Start trading engine"""
        if not self.instrument_configs:
            logger.error("No instruments configured. Cannot start trading.")
            return
        
        self.running = True
        logger.info("Trading engine started")
        
        # Start trading loops for each instrument
        tasks = []
        for instrument in self.instrument_configs.keys():
            task = asyncio.create_task(self._trading_loop(instrument))
            tasks.append(task)
        
        await asyncio.gather(*tasks)
    
    async def _trading_loop(self, instrument: Instrument):
        """Main trading loop for an instrument"""
        config = self.instrument_configs[instrument]
        
        while self.running:
            try:
                # Check if within trading window
                if not is_within_trading_window(config.start_time, config.end_time):
                    await asyncio.sleep(60)
                    continue
                
                if not is_market_open():
                    logger.warning("Market is closed")
                    await asyncio.sleep(300)
                    continue
                
                # Get filtered options
                underlying_symbol = UPSTOX_SYMBOLS[instrument]
                
                # Process BUY strategy
                if 'buy' in self.active_strategies[instrument]:
                    await self._process_buy_strategy(
                        instrument, underlying_symbol, config
                    )
                
                # Process SELL strategy
                if 'sell' in self.active_strategies[instrument]:
                    await self._process_sell_strategy(
                        instrument, underlying_symbol, config
                    )
                
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Trading loop error for {instrument.value}: {e}")
                await asyncio.sleep(5)
    
    async def _process_buy_strategy(
        self, 
        instrument: Instrument, 
        underlying_symbol: str,
        config: InstrumentConfig
    ):
        """Process BUY strategy for instrument"""
        strategy = self.active_strategies[instrument]['buy']
        
        # Get options
        call_opt, put_opt = await self.option_chain_service.get_filtered_options(
            instrument, "BUY", underlying_symbol
        )
        
        if not call_opt or not put_opt:
            return
        
        # Subscribe to WebSocket for real-time data
        async def on_candle(candle: Candle):
            signal = strategy.process_candle(candle)
            
            if signal == "BUY":
                # Enter position
                await self._enter_position(
                    instrument, call_opt, put_opt, config, "BUY"
                )
            elif signal == "SELL":
                # Exit position
                await self._exit_position(instrument, "BUY")
        
        # Subscribe if not already
        if call_opt.call_instrument_token:
            await self.websocket_handler.subscribe(
                call_opt.call_instrument_token,
                config.timeframe,
                on_candle
            )
    
    async def _process_sell_strategy(
        self, 
        instrument: Instrument, 
        underlying_symbol: str,
        config: InstrumentConfig
    ):
        """Process SELL strategy for instrument"""
        strategy = self.active_strategies[instrument]['sell']
        
        # Get options with SELL premium range
        call_opt, put_opt = await self.option_chain_service.get_filtered_options(
            instrument, "SELL", underlying_symbol
        )
        
        if not call_opt or not put_opt:
            return
        
        async def on_candle(candle: Candle):
            signal = strategy.process_candle(candle)
            
            if signal == "SELL":
                await self._enter_position(
                    instrument, call_opt, put_opt, config, "SELL"
                )
            elif signal == "BUY":
                await self._exit_position(instrument, "SELL")
        
        if call_opt.call_instrument_token:
            await self.websocket_handler.subscribe(
                call_opt.call_instrument_token,
                config.timeframe,
                on_candle
            )
    
    async def _enter_position(
        self, 
        instrument: Instrument,
        call_opt,
        put_opt,
        config: InstrumentConfig,
        strategy_type: str
    ):
        """Enter both CALL and PUT positions"""
        side = OrderSide.BUY if strategy_type == "BUY" else OrderSide.SELL
        
        # Place CALL order
        if call_opt.call_instrument_token:
            await self.order_manager.place_order_with_iceberg(
                instrument_token=call_opt.call_instrument_token,
                total_quantity=config.lot_size,
                side=side,
                option_type=f"CALL {call_opt.strike_price}"
            )
        
        # Place PUT order
        if put_opt.put_instrument_token:
            await self.order_manager.place_order_with_iceberg(
                instrument_token=put_opt.put_instrument_token,
                total_quantity=config.lot_size,
                side=side,
                option_type=f"PUT {put_opt.strike_price}"
            )
        
        logger.info(f"Entered {strategy_type} position for {instrument.value}")
    
    async def _exit_position(self, instrument: Instrument, strategy_type: str):
        """Exit positions for instrument"""
        positions = await self.upstox_client.get_positions()
        await self.order_manager.exit_all_positions(positions)
        logger.info(f"Exited {strategy_type} position for {instrument.value}")
    
    async def stop_trading(self):
        """Stop trading engine"""
        self.running = False
        await self.websocket_handler.disconnect()
        logger.info("Trading engine stopped")