"""
Live Trading Service
Unified interface for paper and live trading execution
"""
import logging
from typing import Optional, Dict, Any, Literal
from decimal import Decimal
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger("live-trading")


class TradingMode(Enum):
    PAPER = "PAPER"
    LIVE = "LIVE"


@dataclass
class TradeResult:
    success: bool
    order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    quantity: Optional[Decimal] = None
    price: Optional[Decimal] = None
    executed_qty: Optional[Decimal] = None
    status: Optional[str] = None
    mode: str = "PAPER"
    error: Optional[str] = None
    latency_ms: Optional[float] = None

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "order_id": self.order_id,
            "symbol": self.symbol,
            "side": self.side,
            "quantity": float(self.quantity) if self.quantity else None,
            "price": float(self.price) if self.price else None,
            "executed_qty": float(self.executed_qty) if self.executed_qty else None,
            "status": self.status,
            "mode": self.mode,
            "error": self.error,
            "latency_ms": self.latency_ms
        }


class LiveTradingService:
    """
    Unified trading service that switches between paper and live modes.
    
    Features:
    - Automatic mode detection based on user settings
    - Fallback to paper if live trading fails
    - Uniform API for both modes
    - Redis event broadcasting
    """
    
    def __init__(self, user_email: str, db_session=None):
        self.user_email = user_email
        self.db_session = db_session
        self._binance_service = None
        self._mode = TradingMode.PAPER
    
    async def initialize(self) -> bool:
        """
        Initialize the service, checking if live trading is available.
        Returns True if live trading is configured, False for paper only.
        """
        try:
            # Check if user has Binance API keys
            if not self.db_session:
                logger.info(f"No DB session, using paper mode for {self.user_email}")
                return False
            
            from services.binance_trading import create_binance_service_for_user
            from sqlalchemy import text
            
            # Get user ID from email
            result = await self.db_session.execute(
                text("SELECT id FROM users WHERE email = :email"),
                {"email": self.user_email}
            )
            row = result.fetchone()
            
            if not row:
                logger.warning(f"User {self.user_email} not found")
                return False
            
            user_id = row[0]
            
            # Try to create Binance service
            service = await create_binance_service_for_user(user_id, self.db_session)
            
            if service:
                # Test connection
                if await service.test_connection():
                    self._binance_service = service
                    self._mode = TradingMode.LIVE
                    logger.info(f"✅ Live trading enabled for {self.user_email}")
                    return True
                else:
                    logger.warning(f"Binance connection test failed for {self.user_email}")
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to initialize live trading: {e}")
            return False
    
    @property
    def mode(self) -> TradingMode:
        return self._mode
    
    @property
    def is_live(self) -> bool:
        return self._mode == TradingMode.LIVE
    
    async def place_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: float,
        order_type: str = "MARKET",
        price: Optional[float] = None,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        use_executor: bool = False
    ) -> TradeResult:
        """
        Place an order in either paper or live mode.
        
        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            side: "BUY" or "SELL"
            quantity: Order quantity
            order_type: "MARKET" or "LIMIT"
            price: Limit price (required for LIMIT orders)
            stop_loss: Optional SL price
            take_profit: Optional TP price
            use_executor: Try Rust executor for low-latency execution
        """
        import time
        start_time = time.perf_counter()
        
        try:
            # 1. Try Rust executor if requested
            if use_executor:
                result = await self._execute_via_rust(symbol, side, quantity, order_type, price)
                if result.success:
                    result.latency_ms = (time.perf_counter() - start_time) * 1000
                    await self._broadcast_trade(result)
                    return result
                # Fallback to regular execution if Rust fails
                logger.warning("Rust executor failed, falling back to regular execution")
            
            # 2. Execute based on mode
            if self._mode == TradingMode.LIVE and self._binance_service:
                result = await self._execute_live(symbol, side, quantity, order_type, price)
            else:
                result = await self._execute_paper(symbol, side, quantity, order_type, price, stop_loss, take_profit)
            
            result.latency_ms = (time.perf_counter() - start_time) * 1000
            
            # 3. Broadcast trade event
            await self._broadcast_trade(result)
            
            # 4. Place SL/TP orders for live trading
            if self._mode == TradingMode.LIVE and result.success:
                if stop_loss or take_profit:
                    await self._place_sl_tp_orders(symbol, side, quantity, stop_loss, take_profit)
            
            return result
            
        except Exception as e:
            logger.error(f"Order execution failed: {e}")
            return TradeResult(
                success=False,
                error=str(e),
                mode=self._mode.value,
                latency_ms=(time.perf_counter() - start_time) * 1000
            )
    
    async def _execute_rust(
        self,
        symbol: str,
        side: str,
        quantity: float,
        order_type: str,
        price: Optional[float]
    ) -> TradeResult:
        """Execute via Rust executor for sub-millisecond latency."""
        try:
            from services.executor_client import get_executor_client
            
            executor = get_executor_client()
            if not await executor.is_available():
                return TradeResult(success=False, error="Executor not available")
            
            result = await executor.execute_order(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=Decimal(str(quantity)),
                price=Decimal(str(price)) if price else None
            )
            
            if "error" in result:
                return TradeResult(success=False, error=result["error"], mode="RUST")
            
            return TradeResult(
                success=True,
                order_id=result.get("order_id"),
                symbol=symbol,
                side=side,
                quantity=Decimal(str(quantity)),
                price=Decimal(str(price)) if price else None,
                executed_qty=Decimal(str(result.get("executed_qty", quantity))),
                status="FILLED",
                mode="RUST"
            )
            
        except Exception as e:
            logger.error(f"Rust executor error: {e}")
            return TradeResult(success=False, error=str(e), mode="RUST")
    
    async def _execute_via_rust(self, symbol, side, quantity, order_type, price) -> TradeResult:
        """Wrapper for Rust execution with fallback."""
        return await self._execute_rust(symbol, side, quantity, order_type, price)
    
    async def _execute_live(
        self,
        symbol: str,
        side: str,
        quantity: float,
        order_type: str,
        price: Optional[float]
    ) -> TradeResult:
        """Execute order on Binance."""
        try:
            qty = Decimal(str(quantity))
            
            if order_type == "MARKET":
                order = await self._binance_service.place_market_order(
                    symbol=symbol,
                    side=side,
                    quantity=qty
                )
            else:
                if not price:
                    return TradeResult(success=False, error="Price required for LIMIT orders")
                order = await self._binance_service.place_limit_order(
                    symbol=symbol,
                    side=side,
                    quantity=qty,
                    price=Decimal(str(price))
                )
            
            return TradeResult(
                success=True,
                order_id=str(order.order_id),
                symbol=order.symbol,
                side=order.side,
                quantity=order.quantity,
                price=order.avg_price or order.price,
                executed_qty=order.executed_qty,
                status=order.status,
                mode="LIVE"
            )
            
        except Exception as e:
            logger.error(f"Live execution failed: {e}")
            # Fallback to paper
            logger.info("Falling back to paper trading")
            return await self._execute_paper(symbol, side, quantity, order_type, price, None, None)
    
    async def _execute_paper(
        self,
        symbol: str,
        side: str,
        quantity: float,
        order_type: str,
        price: Optional[float],
        stop_loss: Optional[float],
        take_profit: Optional[float]
    ) -> TradeResult:
        """Execute order in paper trading mode."""
        try:
            from services.paper_trading import get_paper_engine
            
            engine = get_paper_engine(self.user_email)
            result = engine.place_order(
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price or 0,
                order_type=order_type,
                stop_loss=stop_loss,
                take_profit=take_profit
            )
            
            if "error" in result:
                return TradeResult(success=False, error=result["error"], mode="PAPER")
            
            # Persist to database
            await engine.persist()
            
            return TradeResult(
                success=True,
                order_id=result.get("order_id"),
                symbol=symbol,
                side=side,
                quantity=Decimal(str(quantity)),
                status=result.get("status", "FILLED"),
                mode="PAPER"
            )
            
        except Exception as e:
            logger.error(f"Paper execution failed: {e}")
            return TradeResult(success=False, error=str(e), mode="PAPER")
    
    async def _place_sl_tp_orders(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_loss: Optional[float],
        take_profit: Optional[float]
    ):
        """
        Place stop-loss and take-profit orders for live trading.
        Uses OCO order when both SL and TP are specified.
        Falls back to separate orders if OCO fails.
        """
        try:
            qty = Decimal(str(quantity))
            
            # For a BUY position, SL/TP are SELL orders
            exit_side = "SELL" if side == "BUY" else "BUY"
            
            if stop_loss and take_profit:
                # Try OCO order first (most efficient)
                try:
                    await self._binance_service.place_oco_order(
                        symbol=symbol,
                        side=exit_side,
                        quantity=qty,
                        price=Decimal(str(take_profit)),  # TP
                        stop_price=Decimal(str(stop_loss)),  # SL trigger
                        stop_limit_price=Decimal(str(stop_loss * 0.995))  # SL limit (0.5% slippage)
                    )
                    logger.info(f"🛡️ OCO order placed: {symbol} SL={stop_loss:.6f} TP={take_profit:.6f}")
                except Exception as oco_error:
                    # OCO failed, try separate orders
                    logger.warning(f"OCO order failed for {symbol}: {oco_error}. Trying separate orders...")
                    
                    # Place SL order
                    try:
                        await self._binance_service.place_stop_loss_order(
                            symbol=symbol,
                            quantity=qty,
                            stop_price=Decimal(str(stop_loss))
                        )
                        logger.info(f"🛑 Stop-loss placed: {symbol} @ {stop_loss:.6f}")
                    except Exception as sl_error:
                        logger.error(f"SL order failed for {symbol}: {sl_error}")
                    
                    # Place TP order (as limit order)
                    try:
                        await self._binance_service.place_limit_order(
                            symbol=symbol,
                            side=exit_side,
                            quantity=qty,
                            price=Decimal(str(take_profit))
                        )
                        logger.info(f"🎯 Take-profit placed: {symbol} @ {take_profit:.6f}")
                    except Exception as tp_error:
                        logger.error(f"TP order failed for {symbol}: {tp_error}")
            
            elif stop_loss:
                await self._binance_service.place_stop_loss_order(
                    symbol=symbol,
                    quantity=qty,
                    stop_price=Decimal(str(stop_loss))
                )
                logger.info(f"🛑 Stop-loss placed: {symbol} @ {stop_loss:.6f}")
            
            elif take_profit:
                await self._binance_service.place_take_profit_order(
                    symbol=symbol,
                    quantity=qty,
                    stop_price=Decimal(str(take_profit))
                )
                logger.info(f"🎯 Take-profit placed: {symbol} @ {take_profit:.6f}")
                
        except Exception as e:
            logger.error(f"Failed to place SL/TP orders for {symbol}: {e}")
    
    async def _broadcast_trade(self, result: TradeResult):
        """Broadcast trade execution via Redis."""
        try:
            from constants import REDIS_URL, REDIS_CHANNEL_EXECUTIONS
            from redis import asyncio as aioredis
            import json
            
            redis = aioredis.from_url(REDIS_URL, decode_responses=True)
            
            message = {
                "type": "TRADE_EXECUTED",
                "data": {
                    "user_id": self.user_email,
                    **result.to_dict()
                }
            }
            
            await redis.publish(REDIS_CHANNEL_EXECUTIONS, json.dumps(message))
            await redis.close()
            
        except Exception as e:
            logger.debug(f"Failed to broadcast trade: {e}")
    
    async def get_balance(self, asset: str = "USDT") -> Decimal:
        """Get balance for an asset."""
        if self._mode == TradingMode.LIVE and self._binance_service:
            return await self._binance_service.get_balance(asset)
        else:
            from services.paper_trading import get_paper_engine
            engine = get_paper_engine(self.user_email)
            return engine.balance
    
    async def get_positions(self) -> list:
        """Get open positions."""
        if self._mode == TradingMode.LIVE and self._binance_service:
            positions = await self._binance_service.get_positions()
            return [
                {
                    "symbol": p.symbol,
                    "quantity": float(p.quantity),
                    "entry_price": float(p.avg_entry_price),
                    "current_price": float(p.current_price),
                    "unrealized_pnl": float(p.unrealized_pnl),
                    "unrealized_pnl_pct": float(p.unrealized_pnl_pct)
                }
                for p in positions
            ]
        else:
            from services.paper_trading import get_paper_engine
            engine = get_paper_engine(self.user_email)
            return engine.get_positions()
    
    async def close_position(self, symbol: str) -> TradeResult:
        """Close an open position."""
        try:
            if self._mode == TradingMode.LIVE and self._binance_service:
                # Get current position
                positions = await self._binance_service.get_positions()
                position = next((p for p in positions if p.symbol == symbol), None)
                
                if not position:
                    return TradeResult(success=False, error=f"No position for {symbol}")
                
                # Determine side for closing
                side = "SELL" if position.quantity > 0 else "BUY"
                quantity = abs(float(position.quantity))
                
                return await self.place_order(
                    symbol=symbol,
                    side=side,
                    quantity=quantity,
                    order_type="MARKET"
                )
            else:
                from services.paper_trading import get_paper_engine
                engine = get_paper_engine(self.user_email)
                result = engine.close_position(symbol)
                
                if "error" in result:
                    return TradeResult(success=False, error=result["error"], mode="PAPER")
                
                # Persist to database
                await engine.persist()
                
                return TradeResult(
                    success=True,
                    symbol=symbol,
                    mode="PAPER"
                )
                
        except Exception as e:
            return TradeResult(success=False, error=str(e))


# Singleton cache
_live_services: Dict[str, LiveTradingService] = {}

def get_live_trading_service(user_email: str) -> LiveTradingService:
    """Get or create a LiveTradingService for a user."""
    if user_email not in _live_services:
        _live_services[user_email] = LiveTradingService(user_email)
    return _live_services[user_email]

async def create_live_trading_service(user_email: str, db_session) -> LiveTradingService:
    """Create and initialize a LiveTradingService with DB session."""
    service = LiveTradingService(user_email, db_session)
    await service.initialize()
    return service
