import logging
import asyncio
from typing import Dict, Any
from services.social_service import social_service


logger = logging.getLogger("copy_trading")

class CopyTradingService:
    """
    Handles the execution of copy trades.
    Listens to leader trades and replicates them for followers.
    """
    
    def __init__(self):
        pass

    def on_leader_trade(self, leader_id: str, symbol: str, side: str, price: float, quantity_pct: float = 0.1):
        """
        Triggered when a leader executes a trade.
        Replicates the trade for all active followers.
        """
        try:
            # Convert leader_id to int if needed (Mock DB uses int)
            try:
                lid = int(leader_id)
            except ValueError:
                return # Skip if leader_id is not int (system users etc)

            followers = social_service.get_active_copy_relations(lid)
            
            if not followers:
                return

            logger.info(f"Replicating trade from Leader {lid} to {len(followers)} followers for {symbol} {side}")

            for rel in followers:
                try:
                    follower_id = str(rel.follower_id)
                    from services.paper_trading import get_paper_engine
                    follower_engine = get_paper_engine(follower_id)
                    
                    # Logic: Use fixed percentage of allocated copy amount
                    # Default: 10% of allocated amount per trade
                    allocation = float(rel.allocated_amount)
                    trade_amount = allocation * quantity_pct
                    
                    if trade_amount < 10: # Minimum trade size
                        logger.warning(f"Skipping copy trade for {follower_id}: Amount {trade_amount} too small")
                        continue
                        
                    quantity = trade_amount / price
                    
                    # Ensure engine has current price
                    follower_engine.update_price(symbol, price)

                    # Execute synchronous place_order
                    # In a real async app we might want to offload this
                    res = follower_engine.place_order(
                        symbol=symbol,
                        side=side,
                        quantity=quantity,
                        order_type="MARKET", # Always Market for copy for now
                        market_condition="COPY_TRADE"
                    )
                    
                    if res.get("success"):
                        logger.info(f"✅ Copy trade success for follower {follower_id}: {symbol} {side}")
                    else:
                        logger.error(f"❌ Copy trade failed for follower {follower_id}: {res.get('error')}")

                except Exception as e:
                    logger.error(f"Error processing follower {rel.follower_id}: {e}")

        except Exception as e:
            logger.error(f"Copy trade execution error: {e}")

# Global Instance
copy_trading_service = CopyTradingService()
