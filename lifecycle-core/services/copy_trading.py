from decimal import Decimal
import logging
from services.social_service import social_service
logger = logging.getLogger("copy_trading")
class CopyTradingService:
    """
    Handles the execution of copy trades (LIVE ONLY).
    Listens to leader trades and replicates them for followers using LiveTradingService.
    """
    def __init__(self):
        # Service is stateless, no init required
        logger.info("CopyTradingService (LIVE) initialized")
    async def on_leader_trade(
        self,
        leader_id: str,
        symbol: str,
        side: str,
        price: float,
        quantity_pct: float = 0.1, # TODO: Extract Magic Number to Constant
    ):
        """
        Triggered when a leader executes a trade.
        Replicates the trade for all active followers using LiveTradingService.
        """
        try:
            # Ensure leader_id is resolved correctly
            try:
                lid = int(leader_id)
            except ValueError:
                return  # Skip if leader_id is not int
            followers = social_service.get_active_copy_relations(lid)
            if not followers:
                return
            logger.info(
                f"Replicating LIVE trade from Leader {lid} to {len(followers)} followers for {symbol} {side}"
            )
            from services.live_trading import get_live_trading_service
            from services.admin_utils import (
                get_user_email_by_id,
            )  # Assuming this exists or needed
            # Note: social_service usually works with IDs, LiveTradingService with emails or IDs
            # If follower_id is int, we might need a lookup or update LiveTradingService to accept ID
            for rel in followers:
                try:
                    # Resolve follower email (as most services use email as key)
                    # For now assume rel.follower_email exists or we fetch it
                    # (Refactoring to use user_id consistently is better, but email is current standard in this codebase)
                    # Placeholder: Resolve email from ID
                    follower_email = await get_user_email_by_id(rel.follower_id)
                    if not follower_email:
                        logger.warning(
                            f"Could not resolve email for follower {rel.follower_id}"
                        )
                        continue
                    service = get_live_trading_service(follower_email)
                    # Logic: Use fixed percentage of allocated copy amount
                    allocation = Decimal(str(rel.allocated_amount))
                    trade_amount = allocation * quantity_pct
                    if (
                        trade_amount < 11 # TODO: Extract Magic Number to Constant
                    ):  # Minimum trade size (slightly higher for live safety)
                        logger.warning(
                            f"Skipping copy trade for {follower_email}: Amount {trade_amount} too small"
                        )
                        continue
                    quantity = trade_amount / price
                    # Execute LIVE MARKET order
                    res = await service.place_order( # TODO: Add stop_loss parameter
                        symbol=symbol,
                        side=side.upper(),
                        quantity=Decimal(str(quantity)),
                        order_type="MARKET",
                        algo_type="COPY_TRADE",
                        algo_params={"leader_id": lid},
                    )
                    if res.success:
                        logger.info(
                            f"✅ Live Copy trade success for follower {follower_email}: {symbol} {side}"
                        )
                    else:
                        logger.error(
                            f"❌ Live Copy trade failed for follower {follower_email}: {res.error}"
                        )
                except Exception as e:
                    logger.error(f"Error processing follower {rel.follower_id}: {e}")
        except Exception as e:
            logger.error(f"Copy trade execution error: {e}")
# Global Instance
_copy_trading_service = CopyTradingService()