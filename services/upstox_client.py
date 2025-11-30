import httpx
from typing import List, Dict, Optional
from datetime import datetime

from config.settings import settings
from core.token_manager import TokenManager
from models.trade_models import OrderRequest, OrderSide
from utils.logger import logger


class UpstoxClient:
    """Upstox API wrapper"""
    
    def __init__(self, token_manager: TokenManager):
        self.token_manager = token_manager
        self.base_url = settings.UPSTOX_BASE_URL
        
    async def _get_headers(self) -> Dict[str, str]:
        """Get authorization headers"""
        token = await self.token_manager.get_access_token()
        return {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
    
    async def get_profile(self) -> Dict:
        """Get user profile"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/user/profile",
                headers=await self._get_headers()
            )
            response.raise_for_status()
            return response.json()
    
    async def get_option_chain(self, symbol: str, expiry: str) -> List[Dict]:
        """Fetch option chain data"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/option/chain",
                params={'instrument_key': symbol, 'expiry_date': expiry},
                headers=await self._get_headers()
            )
            response.raise_for_status()
            return response.json().get('data', [])
    
    async def get_ltp(self, instrument_key: str) -> float:
        """Get Last Traded Price"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/market-quote/ltp",
                params={'instrument_key': instrument_key},
                headers=await self._get_headers()
            )
            response.raise_for_status()
            data = response.json()
            return data['data'][instrument_key]['last_price']
    
    async def place_order(self, order: OrderRequest) -> Dict:
        """Place order on Upstox"""
        payload = {
            'instrument_token': order.instrument_token,
            'quantity': order.quantity,
            'transaction_type': order.side.value,
            'order_type': order.order_type,
            'product': order.product,
            'validity': order.validity,
            'disclosed_quantity': 0,
            'trigger_price': 0
        }
        
        if order.order_type == 'LIMIT' and order.price:
            payload['price'] = order.price
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/order/place",
                json=payload,
                headers=await self._get_headers()
            )
            
            if response.status_code != 200:
                logger.error(f"Order placement failed: {response.text}")
                raise ValueError(f"Order failed: {response.text}")
            
            result = response.json()
            logger.info(f"Order placed: {result.get('data', {}).get('order_id')}")
            return result
    
    async def get_positions(self) -> List[Dict]:
        """Get current positions"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/portfolio/short-term-positions",
                headers=await self._get_headers()
            )
            response.raise_for_status()
            return response.json().get('data', [])
    
    async def exit_position(self, instrument_token: str, quantity: int, side: OrderSide):
        """Exit existing position"""
        exit_side = OrderSide.SELL if side == OrderSide.BUY else OrderSide.BUY
        
        order = OrderRequest(
            instrument_token=instrument_token,
            quantity=quantity,
            side=exit_side,
            order_type='MARKET'
        )
        
        return await self.place_order(order)
    
    async def get_historical_data(
        self, 
        instrument_key: str, 
        interval: str, 
        from_date: str, 
        to_date: str
    ) -> List[Dict]:
        """Get historical candle data"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/historical-candle/{instrument_key}/{interval}/{to_date}/{from_date}",
                headers=await self._get_headers()
            )
            response.raise_for_status()
            return response.json().get('data', {}).get('candles', [])