import json
import asyncio
import websockets
from typing import Dict, Callable, Set
from datetime import datetime
from collections import defaultdict

from config.settings import settings
from core.token_manager import TokenManager
from models.market_data import TickData, Candle
from utils.logger import logger
from utils.time_utils import timeframe_to_seconds, get_current_ist_time


class WebSocketHandler:
    """
    Handles real-time market data via WebSocket
    Aggregates ticks into candles for sub-minute timeframes
    """
    
    def __init__(self, token_manager: TokenManager):
        self.token_manager = token_manager
        self.ws = None
        self.subscribed_instruments: Set[str] = set()
        self.tick_callbacks: Dict[str, Callable] = {}
        self.candle_callbacks: Dict[str, Callable] = {}
        self.running = False
        
        # Candle aggregation
        self.candle_builders: Dict[str, Dict] = defaultdict(dict)
        self.timeframes: Dict[str, int] = {}  # instrument -> seconds
        
    async def connect(self):
        """Establish WebSocket connection"""
        try:
            access_token = await self.token_manager.get_access_token()
            
            # Upstox WebSocket v2 format
            self.ws = await websockets.connect(
                f"{settings.UPSTOX_WEBSOCKET_URL}/v2/feed",
                extra_headers={
                    "Authorization": f"Bearer {access_token}"
                }
            )
            
            self.running = True
            logger.info("WebSocket connected successfully")
            
            # Start message handler
            asyncio.create_task(self._message_handler())
            
        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            raise
    
    async def subscribe(
        self, 
        instrument_token: str, 
        timeframe: str,
        callback: Callable
    ):
        """Subscribe to instrument with candle aggregation"""
        if not self.ws:
            await self.connect()
        
        # Subscribe message
        subscribe_msg = {
            "guid": "someguid",
            "method": "sub",
            "data": {
                "mode": "full",
                "instrumentKeys": [instrument_token]
            }
        }
        
        await self.ws.send(json.dumps(subscribe_msg))
        self.subscribed_instruments.add(instrument_token)
        self.candle_callbacks[instrument_token] = callback
        self.timeframes[instrument_token] = timeframe_to_seconds(timeframe)
        
        logger.info(f"Subscribed to {instrument_token} with {timeframe} timeframe")
    
    async def unsubscribe(self, instrument_token: str):
        """Unsubscribe from instrument"""
        if not self.ws:
            return
        
        unsubscribe_msg = {
            "guid": "someguid",
            "method": "unsub",
            "data": {
                "instrumentKeys": [instrument_token]
            }
        }
        
        await self.ws.send(json.dumps(unsubscribe_msg))
        self.subscribed_instruments.discard(instrument_token)
        self.candle_callbacks.pop(instrument_token, None)
        
        logger.info(f"Unsubscribed from {instrument_token}")
    
    async def _message_handler(self):
        """Handle incoming WebSocket messages"""
        try:
            async for message in self.ws:
                data = json.loads(message)
                
                if data.get('type') == 'feed':
                    await self._process_tick(data)
                    
        except websockets.exceptions.ConnectionClosed:
            logger.warning("WebSocket connection closed")
            self.running = False
        except Exception as e:
            logger.error(f"WebSocket message handler error: {e}")
    
    async def _process_tick(self, tick_data: dict):
        """Process tick and aggregate into candles"""
        feeds = tick_data.get('feeds', {})
        
        for instrument_token, feed in feeds.items():
            if instrument_token not in self.subscribed_instruments:
                continue
            
            ltp = feed.get('ff', {}).get('marketFF', {}).get('ltpc', {}).get('ltp')
            if not ltp:
                continue
            
            tick = TickData(
                instrument_token=instrument_token,
                last_price=ltp,
                timestamp=get_current_ist_time()
            )
            
            # Build candle
            await self._aggregate_candle(instrument_token, tick)
    
    async def _aggregate_candle(self, instrument_token: str, tick: TickData):
        """Aggregate ticks into candles based on timeframe"""
        timeframe_seconds = self.timeframes.get(instrument_token, 60)
        
        # Get current candle builder
        if instrument_token not in self.candle_builders:
            self.candle_builders[instrument_token] = {
                'start_time': tick.timestamp,
                'open': tick.last_price,
                'high': tick.last_price,
                'low': tick.last_price,
                'close': tick.last_price,
                'volume': 0
            }
            return
        
        builder = self.candle_builders[instrument_token]
        
        # Check if candle period completed
        elapsed = (tick.timestamp - builder['start_time']).total_seconds()
        
        if elapsed >= timeframe_seconds:
            # Complete candle
            candle = Candle(
                timestamp=builder['start_time'],
                open=builder['open'],
                high=builder['high'],
                low=builder['low'],
                close=builder['close'],
                volume=builder['volume']
            )
            
            # Call callback
            if instrument_token in self.candle_callbacks:
                await self.candle_callbacks[instrument_token](candle)
            
            # Start new candle
            self.candle_builders[instrument_token] = {
                'start_time': tick.timestamp,
                'open': tick.last_price,
                'high': tick.last_price,
                'low': tick.last_price,
                'close': tick.last_price,
                'volume': 0
            }
        else:
            # Update current candle
            builder['high'] = max(builder['high'], tick.last_price)
            builder['low'] = min(builder['low'], tick.last_price)
            builder['close'] = tick.last_price
    
    async def disconnect(self):
        """Close WebSocket connection"""
        self.running = False
        if self.ws:
            await self.ws.close()
            logger.info("WebSocket disconnected")