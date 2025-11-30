import asyncio
from typing import List
from config.instruments import MAX_LOTS_PER_ORDER, ICEBERG_THRESHOLD
from models.trade_models import OrderRequest, OrderSide
from services.upstox_client import UpstoxClient
from utils.logger import logger


class OrderManager:
    """Handles order placement with iceberg logic for large orders"""
    
    def __init__(self, upstox_client: UpstoxClient):
        self.upstox_client = upstox_client
        
    async def place_order_with_iceberg(
        self,
        instrument_token: str,
        total_quantity: int,
        side: OrderSide,
        option_type: str
    ) -> List[dict]:
        """
        Place order with iceberg mechanism for quantities > 50 lots
        Splits large orders into multiple smaller orders
        """
        
        if total_quantity <= ICEBERG_THRESHOLD:
            # Single order
            order = OrderRequest(
                instrument_token=instrument_token,
                quantity=total_quantity,
                side=side
            )
            result = await self.upstox_client.place_order(order)
            logger.info(
                f"Single order placed: {option_type} {side.value} "
                f"{total_quantity} lots"
            )
            return [result]
        
        # Iceberg: Split into multiple orders
        orders_placed = []
        remaining_qty = total_quantity
        order_num = 1
        
        logger.info(
            f"Iceberg order initiated: Total {total_quantity} lots, "
            f"splitting into {MAX_LOTS_PER_ORDER} lot chunks"
        )
        
        while remaining_qty > 0:
            qty = min(remaining_qty, MAX_LOTS_PER_ORDER)
            
            order = OrderRequest(
                instrument_token=instrument_token,
                quantity=qty,
                side=side
            )
            
            try:
                result = await self.upstox_client.place_order(order)
                orders_placed.append(result)
                logger.info(
                    f"Iceberg order {order_num}: {option_type} {side.value} "
                    f"{qty} lots placed"
                )
                
                remaining_qty -= qty
                order_num += 1
                
                # Small delay between orders to avoid rate limiting
                if remaining_qty > 0:
                    await asyncio.sleep(0.5)
                    
            except Exception as e:
                logger.error(
                    f"Iceberg order {order_num} failed: {e}. "
                    f"Remaining qty: {remaining_qty}"
                )
                # Continue with remaining orders even if one fails
        
        logger.info(
            f"Iceberg order complete: {len(orders_placed)} orders placed, "
            f"Total {total_quantity - remaining_qty} lots executed"
        )
        
        return orders_placed
    
    async def exit_all_positions(self, positions: List[dict]):
        """Exit all open positions"""
        for position in positions:
            try:
                instrument_token = position.get('instrument_token')
                quantity = abs(position.get('quantity', 0))
                
                if quantity == 0:
                    continue
                
                # Determine exit side
                side = (OrderSide.SELL if position.get('quantity') > 0 
                       else OrderSide.BUY)
                
                await self.place_order_with_iceberg(
                    instrument_token=instrument_token,
                    total_quantity=quantity,
                    side=side,
                    option_type=position.get('trading_symbol', 'Unknown')
                )
                
            except Exception as e:
                logger.error(f"Failed to exit position {position}: {e}")