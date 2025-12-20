"""
Paper Trading Service (Demo Mode)
Simulates real trading without using actual funds
"""

import uuid
import json
import os
import logging
import sys
from datetime import datetime
from typing import Dict, List, Optional
from decimal import Decimal
from dataclasses import dataclass, field
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger("paper-trading")

# State file path for persistence (stored in /app/data which is a Docker volume)

# State file path for persistence (stored in /app/data which is a Docker volume)
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)  # Ensure directory exists
STATE_FILE = os.path.join(DATA_DIR, "paper_trading_state.json") # Deprecated for multi-user


from models import OrderStatus, OrderSide, PaperPosition, PaperOrder, PaperTrade
from orm import PaperBalanceTable, PaperPositionTable, PaperOrderTable, PaperTradeHistoryTable, UserTable
from sqlalchemy.future import select
from sqlalchemy import delete
from database import get_db_context
from services.balance_manager import BalanceManager
import asyncio

# Redis broadcast helper for real-time updates
# Now uses standardized event format with timestamps and correlation IDs
# Requirements: 11.1, 11.2
def broadcast_update(update_type: str, data: dict, correlation_id: str = None):
    """
    Broadcast update via Redis for WebSocket clients.
    
    Uses standardized event format with:
    - Timestamp on all events
    - Correlation ID support
    - Consistent structure
    
    Requirements: 11.1, 11.2
    """
    try:
        from services.event_broadcaster import broadcast_update as _broadcast
        _broadcast(update_type, data, correlation_id)
    except ImportError:
        # Fallback to legacy implementation if event_broadcaster not available
        try:
            from constants import REDIS_URL, REDIS_CHANNEL_USER_UPDATES
            from redis import asyncio as aioredis
            import json
            from datetime import datetime
            import uuid
            
            async def _broadcast_legacy():
                try:
                    redis = aioredis.from_url(REDIS_URL, decode_responses=True)
                    message = {
                        "type": update_type, 
                        "data": data,
                        "timestamp": datetime.utcnow().isoformat(),
                        "correlationId": correlation_id or str(uuid.uuid4())
                    }
                    await redis.publish(REDIS_CHANNEL_USER_UPDATES, json.dumps(message))
                    await redis.close()
                except Exception:
                    pass
            
            try:
                loop = asyncio.get_running_loop()
                asyncio.create_task(_broadcast_legacy())
            except RuntimeError:
                pass
        except Exception:
            pass



class PaperTradingEngine:
    """
    Simulates trading with virtual funds
    Perfect for strategy testing and learning
    
    Uses BalanceManager for:
    - 1/3 reserve, 2/3 usable balance calculation
    - Max 10 positions limit
    - Position size validation
    """
    
    def __init__(self, initial_balance: float = None):
        from constants import DEFAULT_SIMULATION_BALANCE
        if initial_balance is None:
            initial_balance = DEFAULT_SIMULATION_BALANCE
        print(f"🚀 PaperTradingEngine Initialized with {initial_balance} USDT")
        self.initial_balance = Decimal(str(initial_balance))
        self.balance = Decimal(str(initial_balance))
        self.loan = Decimal("0")  # Margin Loan
        self.positions: Dict[str, PaperPosition] = {}
        self.orders: List[PaperOrder] = []
        self.trades: List[PaperTrade] = []
        self.prices: Dict[str, Decimal] = {}
        
        # Initialize BalanceManager for reserve/usable calculations
        self._balance_manager = BalanceManager(self.balance)
        
        self.user_id = "default"
        # Try to load saved state
        self._load_state()


    
    def set_user_id(self, user_id: str):
        self.user_id = user_id
        # Reload state for this new user context
        self._load_state()

    @property
    def state_file(self):
        user_id = self.user_id or "default"
        safe_id = user_id.replace("@", "_").replace(".", "_")
        return os.path.join(DATA_DIR, f"paper_trading_state_{safe_id}.json")

    @property
    def balance_manager(self) -> BalanceManager:
        """Get the balance manager, syncing balance if needed"""
        self._balance_manager.total_balance = self.balance
        return self._balance_manager
    
    @property
    def usable_balance(self) -> Decimal:
        """Get usable balance (2/3 of total) via BalanceManager"""
        return self.balance_manager.usable_balance
    
    @property
    def reserved_balance(self) -> Decimal:
        """Get reserved balance (1/3 of total) via BalanceManager"""
        return self.balance_manager.reserved_balance
    
    @property
    def equity(self) -> Decimal:
        """Calculate total equity = balance + unrealized PnL from open positions"""
        unrealized_pnl = Decimal("0")
        for pos in self.positions.values():
            if hasattr(pos, 'unrealized_pnl'):
                unrealized_pnl += Decimal(str(pos.unrealized_pnl))
            elif hasattr(pos, 'current_price') and hasattr(pos, 'entry_price'):
                qty = Decimal(str(pos.quantity))
                entry = Decimal(str(pos.entry_price))
                current = Decimal(str(pos.current_price))
                if pos.side == PositionSide.LONG or pos.side == "LONG":
                    unrealized_pnl += (current - entry) * qty
                else:
                    unrealized_pnl += (entry - current) * qty
        return self.balance + unrealized_pnl

    def _fill_order(self, order: PaperOrder, fill_price: Decimal):
        """Executes a pending order and creates a position"""
        # Deduct balance (if not already deducted? For Limit buy, we usually lock funds. 
        # But here simpliefied: Check balance at Fill time or Order time?
        # Let's check balance at Order time (locking). 
        # Refactoring: We assume funds were locked/checked at placement.
        
        order.status = OrderStatus.FILLED
        order.filled_at = datetime.now()
        
        # Calculate Liquidation (Simplified)
        lev = 1 # Default spot
        
        # Create position
        liq_price = fill_price * Decimal("0.0") # Spot has no liq
        
        position = PaperPosition(
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            entry_price=fill_price,
            current_price=fill_price,
            leverage=1,
            liquidation_price=liq_price,
            stop_loss=order.stop_loss,
            take_profit=order.take_profit,
            trailing_stop_pct=None,  # REMOVED - No longer used
            market_condition=getattr(order, 'market_condition', None)
        )
        
        # Use unique key for multiple positions per symbol
        position_key = f"{order.symbol}_{order.order_id}"
        self.positions[position_key] = position
        print(f"⚡ Order FILLED: {order.symbol} @ {fill_price} (key: {position_key})")

        
        # Trigger Copy Trading
        from services.copy_trading import copy_trading_service
        copy_trading_service.on_leader_trade(
            self.user_id, 
            order.symbol, 
            order.side.value if hasattr(order.side, 'value') else str(order.side), 
            float(fill_price)
        )
        
        self._save_state()
        
        # ✅ Broadcast specific POSITION_OPENED event for real-time UI
        broadcast_update("POSITION_OPENED", {
            "user_id": self.user_id,
            "position_key": position_key,
            "symbol": order.symbol,
            "side": order.side.value,
            "quantity": float(order.quantity),
            "entry_price": float(fill_price),
            "leverage": 1,
            "stop_loss": float(order.stop_loss) if order.stop_loss else None,
            "take_profit": float(order.take_profit) if order.take_profit else None,
            "market_condition": position.market_condition
        })

    def place_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float = 0,
        order_type: str = "MARKET",
        leverage: int = 1,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        market_condition: Optional[str] = None
    ) -> Dict:
        """
        Place a new order (Market or Limit)
        Uses BalanceManager for validation:
        - Validates against usable balance (2/3 of total)
        - Enforces max 10 positions limit
        """
        # 0. INPUT VALIDATION (Security Hardening)
        if quantity <= 0:
            return {"error": "Miktar (quantity) 0'dan büyük olmalı"}
        if order_type == "LIMIT" and price <= 0:
            return {"error": "Limit fiyatı 0'dan büyük olmalı"}
        if stop_loss is not None and stop_loss <= 0:
            return {"error": "Stop Loss fiyatı 0'dan büyük olmalı"}
        if take_profit is not None and take_profit <= 0:
            return {"error": "Take Profit fiyatı 0'dan büyük olmalı"}

        if symbol not in self.prices and order_type == "MARKET":
            return {"error": "Price not available for symbol"}
        
        current_price = self.prices.get(symbol, Decimal("0"))
        order_side = OrderSide.BUY if side.upper() == "BUY" else OrderSide.SELL
        qty = Decimal(str(quantity))
        
        # Determine execution price
        exec_price = current_price
        if order_type == "LIMIT":
            exec_price = Decimal(str(price))
            
        # Calculate Cost
        cost = exec_price * qty
        
        # Use BalanceManager for validation (Requirements 2.4, 4.4, 7.5)
        current_positions = len(self.positions)
        can_open, error_msg = self.balance_manager.can_open_position(cost, current_positions)
        if not can_open:
            return {"error": error_msg}
        
        # Additional check: ensure we have enough total balance for the cost
        if cost > self.balance:
            return {"error": f"Insufficient balance. Required: {cost:.2f}, Available: {self.balance:.2f}"}
        
        # Deduct balance immediately (Lock funds)
        self.balance -= cost
        
        # Create Order
        order = PaperOrder(
            order_id=str(uuid.uuid4()),
            symbol=symbol,
            side=order_side,
            quantity=qty,
            price=exec_price,
            status=OrderStatus.PENDING if order_type == "LIMIT" else OrderStatus.FILLED,
            filled_at=datetime.now() if order_type == "MARKET" else None,
            stop_loss=Decimal(str(stop_loss)) if stop_loss else None,
            take_profit=Decimal(str(take_profit)) if take_profit else None,
            trailing_stop_pct=None,  # REMOVED - No longer used
            market_condition=market_condition
        )
        self.orders.append(order)
        
        if order_type == "MARKET":
            # Immediate Fill - position already created in _fill_order
            self._fill_order(order, exec_price)
            # SL/TP is already applied via order object in _fill_order
        
        # Audit logging for position open (Requirements: 14.5)
        try:
            from services.financial_safety import financial_safety_service
            import asyncio
            
            async def log_position():
                await financial_safety_service.log_position_open(
                    user_id=0,  # Will be resolved from user_id string
                    symbol=symbol,
                    side=side,
                    quantity=qty,
                    entry_price=exec_price,
                    position_key=f"{symbol}_{order.order_id}"
                )
            
            try:
                loop = asyncio.get_running_loop()
                asyncio.create_task(log_position())
            except RuntimeError:
                pass  # No event loop, skip audit logging
        except Exception as audit_error:
            logger.warning(f"Audit logging failed: {audit_error}")
        
        return {
            "success": True,
            "order_id": order.order_id,
            "status": order.status.value
        }
    
    def close_position(self, symbol_or_key: str) -> Dict:
        """Close an open position by symbol or position key"""
        # If it's a direct position key (e.g., BTCUSDT_uuid), use it directly
        if symbol_or_key in self.positions:
            return self._close_position(symbol_or_key, "MANUAL")
        
        # Otherwise, find the first position matching the symbol
        for pos_key in list(self.positions.keys()):
            if pos_key.startswith(f"{symbol_or_key}_"):
                return self._close_position(pos_key, "MANUAL")
        
        return {"error": f"No open position found for {symbol_or_key}"}
    
    def _close_position(self, position_key: str, reason: str = "MANUAL") -> Dict:
        """Internal close position method"""
        if position_key not in self.positions:
            return {"error": "No open position for symbol"}
        
        pos = self.positions[position_key]
        # Use actual symbol (e.g. BTCUSDT) for price lookup, not position key
        actual_symbol = pos.symbol
        exit_price = self.prices.get(actual_symbol, pos.current_price)
        
        # LOG the close event
        print(f"📌 POSITION CLOSED: {actual_symbol} | Reason: {reason} | Entry: {pos.entry_price} | Exit: {exit_price}")
        
        # Calculate PnL
        if pos.side == OrderSide.BUY:
            pnl = (exit_price - pos.entry_price) * pos.quantity
        else:
            pnl = (pos.entry_price - exit_price) * pos.quantity
        
        cost = pos.entry_price * pos.quantity
        pnl_pct = float((pnl / cost) * 100) if cost > 0 else 0.0
        
        # Add back to balance (Original Margin + PnL)
        # Margin = (Entry * Qty) / Lev
        margin = (pos.entry_price * pos.quantity) / Decimal(pos.leverage)
        self.balance += margin + pnl
        
        # Record trade - use actual symbol, not position key
        trade = PaperTrade(
            trade_id=str(uuid.uuid4()),
            symbol=actual_symbol,  # Fixed: Use actual symbol not position key
            side=pos.side,
            quantity=pos.quantity,
            entry_price=pos.entry_price,
            exit_price=exit_price,
            pnl=pnl,
            pnl_pct=pnl_pct,
            opened_at=pos.opened_at,
            closed_at=datetime.now()
        )
        self.trades.append(trade)
        
        # Remove position
        del self.positions[position_key]
        
        self._save_state()
        
        # ✅ Broadcast specific POSITION_CLOSED event for real-time UI
        broadcast_update("POSITION_CLOSED", {
            "user_id": self.user_id,
            "position_key": position_key,
            "symbol": actual_symbol,
            "pnl": float(pnl),
            "pnl_pct": pnl_pct,
            "exit_price": float(exit_price),
            "entry_price": float(pos.entry_price),
            "reason": reason
        })
        
        # ✅ Also broadcast TRADE_EXECUTED for trade history
        broadcast_update("TRADE_EXECUTED", {
            "user_id": self.user_id,
            "trade_id": trade.trade_id,
            "symbol": actual_symbol,
            "side": pos.side.value,
            "quantity": float(pos.quantity),
            "entry_price": float(pos.entry_price),
            "exit_price": float(exit_price),
            "pnl": float(pnl),
            "pnl_pct": pnl_pct
        })
        
        # Audit logging for position close (Requirements: 14.5)
        try:
            from services.financial_safety import financial_safety_service
            import asyncio
            
            async def log_close():
                await financial_safety_service.log_position_close(
                    user_id=0,  # Will be resolved from user_id string
                    symbol=actual_symbol,
                    side=pos.side.value,
                    quantity=pos.quantity,
                    entry_price=pos.entry_price,
                    exit_price=exit_price,
                    pnl=pnl,
                    position_key=position_key,
                    reason=reason
                )
            
            try:
                loop = asyncio.get_running_loop()
                asyncio.create_task(log_close())
            except RuntimeError:
                pass  # No event loop, skip audit logging
        except Exception as audit_error:
            logger.warning(f"Audit logging failed: {audit_error}")
        
        return {
            "success": True,
            "trade_id": trade.trade_id,
            "symbol": actual_symbol,  # Fixed: Return actual symbol
            "side": pos.side.value,
            "entry_price": float(pos.entry_price),
            "exit_price": float(exit_price),
            "pnl": float(pnl),
            "pnl_pct": pnl_pct,
            "reason": reason
        }

    def borrow(self, amount: float) -> Dict:
        """Borrow funds (Margin)"""
        amt = Decimal(str(amount))
        # Max borrow limit (e.g. 2x of equity)
        equity = self.balance + sum(p.unrealized_pnl for p in self.positions.values()) - self.loan
        max_borrow = equity * 2 
        
        if self.loan + amt > max_borrow:
             return {"error": f"Borrow limit exceeded. Max total loan: {max_borrow:.2f}"}

        self.loan += amt
        self.balance += amt
        return {"success": True, "loan": float(self.loan), "balance": float(self.balance)}

    def repay(self, amount: float) -> Dict:
        """Repay loan"""
        amt = Decimal(str(amount))
        if amt > self.loan:
            return {"error": "Repay amount exceeds huge loan"}
        if amt > self.balance:
            return {"error": "Insufficient balance to repay"}
            
        self.loan -= amt
        self.balance -= amt
        return {"success": True, "loan": float(self.loan), "balance": float(self.balance)}
    
    def get_portfolio(self) -> Dict:
        """Get current portfolio state with balance breakdown from BalanceManager"""
        total_unrealized_pnl = Decimal("0")
        for pos in self.positions.values():
            pnl = getattr(pos, 'unrealized_pnl', 0)
            total_unrealized_pnl += Decimal(str(pnl)) if pnl else Decimal("0")
        
        total_assets = self.balance + total_unrealized_pnl
        equity = total_assets - self.loan
        
        # Margin Level = Total Assets / Loan (if loan > 0)
        margin_level = 999.0
        if self.loan > 0:
            margin_level = float(total_assets / self.loan)
        
        # Get balance breakdown from BalanceManager (Requirements 7.1, 7.6)
        balance_snapshot = self.balance_manager.get_balance_snapshot(len(self.positions))
        
        return {
            "balance": float(self.balance),
            "equity": float(equity),
            "loan": float(self.loan),
            "margin_level": margin_level,
            "unrealized_pnl": float(total_unrealized_pnl),
            "initial_balance": float(self.initial_balance),
            "total_return": float(equity - self.initial_balance),
            "total_return_pct": float((equity - self.initial_balance) / self.initial_balance * 100),
            "open_positions": len(self.positions),
            "total_trades": len(self.trades),
            # Balance breakdown from BalanceManager
            "reserved_balance": balance_snapshot["reserved"],
            "usable_balance": balance_snapshot["usable"],
            "max_positions": balance_snapshot["max_positions"],
            "available_slots": balance_snapshot["available_slots"],
            "max_position_size": balance_snapshot["max_position_size"]
        }
    
    def get_positions(self) -> List[Dict]:
        """Get all open positions"""
        return [
            {
                "position_key": pos_key,  # Unique key for closing this specific position
                "symbol": pos.symbol,
                "side": pos.side.value,
                "quantity": float(pos.quantity),
                "entry_price": float(pos.entry_price),
                "current_price": float(pos.current_price),
                "unrealized_pnl": float(pos.unrealized_pnl),
                "unrealized_pnl_pct": pos.unrealized_pnl_pct,
                "stop_loss": float(pos.stop_loss) if pos.stop_loss else None,
                "take_profit": float(pos.take_profit) if pos.take_profit else None,
                "market_condition": pos.market_condition,
                "opened_at": pos.opened_at.isoformat()
            }
            for pos_key, pos in self.positions.items()
        ]
    
    def get_trade_history(self, limit: int = 50) -> List[Dict]:
        """Get trade history"""
        return [
            {
                "trade_id": trade.trade_id,
                "symbol": trade.symbol,
                "side": trade.side.value,
                "quantity": float(trade.quantity),
                "entry_price": float(trade.entry_price),
                "exit_price": float(trade.exit_price),
                "pnl": float(trade.pnl),
                "pnl_pct": trade.pnl_pct,
                "opened_at": trade.opened_at.isoformat(),
                "closed_at": trade.closed_at.isoformat()
            }
            for trade in reversed(self.trades[-limit:])
        ]
    
    def get_performance_stats(self) -> Dict:
        """Calculate performance statistics"""
        if not self.trades:
            return {
                "total_trades": 0,
                "winning_trades": 0,
                "losing_trades": 0,
                "win_rate": 0.0,
                "total_pnl": 0.0,
                "avg_win": 0.0,
                "avg_loss": 0.0,
                "profit_factor": 0.0,
                "best_trade": None,
                "worst_trade": None
            }
        
        wins = [t for t in self.trades if t.pnl > 0]
        losses = [t for t in self.trades if t.pnl < 0]
        
        total_wins = sum(t.pnl for t in wins)
        total_losses = abs(sum(t.pnl for t in losses))
        
        best = max(self.trades, key=lambda t: float(t.pnl))
        worst = min(self.trades, key=lambda t: float(t.pnl))
        
        return {
            "total_trades": len(self.trades),
            "winning_trades": len(wins),
            "losing_trades": len(losses),
            "win_rate": len(wins) / len(self.trades) * 100 if self.trades else 0,
            "total_pnl": float(sum(t.pnl for t in self.trades)),
            "avg_win": float(total_wins / len(wins)) if wins else 0,
            "avg_loss": float(total_losses / len(losses)) if losses else 0,
            "profit_factor": float(total_wins / total_losses) if total_losses > 0 else 0,
            "best_trade": {
                "symbol": best.symbol,
                "pnl": float(best.pnl),
                "pnl_pct": best.pnl_pct
            },
            "worst_trade": {
                "symbol": worst.symbol,
                "pnl": float(worst.pnl),
                "pnl_pct": worst.pnl_pct
            }
        }
    
    def _should_trigger_liquidation(self, pos: PaperPosition) -> bool:
        """Check if position should be liquidated"""
        if pos.liquidation_price <= 0: return False
        
        if pos.side == OrderSide.BUY:
            return pos.current_price <= pos.liquidation_price
        else:
            return pos.current_price >= pos.liquidation_price

    def _should_trigger_sl(self, pos: PaperPosition) -> bool:
        """
        Check if Stop Loss should trigger.
        LOSS-BASED: Triggers when current loss <= SL loss (negative profit)
        """
        if not pos.stop_loss: 
            return False
        
        # Calculate SL loss (profit at SL price - will be negative)
        if pos.side == OrderSide.BUY:
            sl_pnl = (pos.stop_loss - pos.entry_price) * pos.quantity
        else:
            sl_pnl = (pos.entry_price - pos.stop_loss) * pos.quantity
        
        # Current unrealized profit (negative = loss)
        current_pnl = pos.unrealized_pnl
        
        # Trigger when current profit <= SL profit (i.e., loss exceeds SL threshold)
        return current_pnl <= sl_pnl

    def _should_trigger_tp(self, pos: PaperPosition) -> bool:
        """
        Check if Take Profit should trigger.
        PROFIT-BASED: Triggers when current profit >= TP profit
        """
        if not pos.take_profit: 
            return False
        
        # Calculate TP profit (profit at TP price)
        if pos.side == OrderSide.BUY:
            tp_pnl = (pos.take_profit - pos.entry_price) * pos.quantity
        else:
            tp_pnl = (pos.entry_price - pos.take_profit) * pos.quantity
        
        # Current unrealized profit
        current_pnl = pos.unrealized_pnl
        
        # Trigger when current profit >= TP profit
        return current_pnl >= tp_pnl

    def _save_state(self):
        """Save current state to file for persistence"""
        try:
            # Serialize positions
            positions_data = {}
            for symbol, pos in self.positions.items():
                positions_data[symbol] = {
                    "symbol": pos.symbol,
                    "side": pos.side.value,
                    "quantity": str(pos.quantity),
                    "entry_price": str(pos.entry_price),
                    "current_price": str(pos.current_price),
                    "leverage": pos.leverage,
                    "liquidation_price": str(pos.liquidation_price),
                    "stop_loss": str(pos.stop_loss) if pos.stop_loss else None,
                    "take_profit": str(pos.take_profit) if pos.take_profit else None,
                    "trailing_stop_pct": str(pos.trailing_stop_pct) if pos.trailing_stop_pct else None,
                    "opened_at": pos.opened_at.isoformat()
                }
            
            # Serialize trades (last 500 to avoid file bloat)
            trades_data = []
            for trade in self.trades[-500:]:
                trades_data.append({
                    "trade_id": trade.trade_id,
                    "symbol": trade.symbol,
                    "side": trade.side.value,
                    "quantity": str(trade.quantity),
                    "entry_price": str(trade.entry_price),
                    "exit_price": str(trade.exit_price),
                    "pnl": str(trade.pnl),
                    "pnl_pct": trade.pnl_pct,
                    "opened_at": trade.opened_at.isoformat(),
                    "closed_at": trade.closed_at.isoformat()
                })
            
            state = {
                "initial_balance": str(self.initial_balance),
                "balance": str(self.balance),
                "loan": str(self.loan),
                "positions": positions_data,
                "trades": trades_data  # NEW: Save trade history
            }
            with open(self.state_file, 'w') as f:
                json.dump(state, f)
            logger.info(f"💾 Saved state for {self.user_id}: balance={self.balance}")
        except Exception as e:
            logger.error(f"❌ Could not save paper trading state for {self.user_id}: {e}")
    
    async def restore(self):
        """Restore state from Database"""
        try:
            # 1. Resolve User ID (Email -> ID)
            user_db_id = None
            async with get_db_context() as db:
                result = await db.execute(select(UserTable).where(UserTable.email == self.user_id))
                user = result.scalars().first()
                if user:
                    user_db_id = user.id
            
            if not user_db_id:
                print(f"⚠️ User not found for {self.user_id}, skipping DB restore")
                return

            async with get_db_context() as db:
                # 2. Restore Balance
                bal_result = await db.execute(select(PaperBalanceTable).where(PaperBalanceTable.user_id == user_db_id))
                bal_row = bal_result.scalars().first()
                if bal_row:
                    self.balance = bal_row.balance
                    print(f"💵 Restored Balance for {self.user_id}: {self.balance}")

                # 3. Restore Positions
                pos_result = await db.execute(select(PaperPositionTable).where(PaperPositionTable.user_id == user_db_id))
                for row in pos_result.scalars().all():
                    # Map DB row to PaperPosition model
                    pos = PaperPosition(
                        symbol=row.symbol,
                        side=OrderSide(row.side),
                        quantity=row.quantity,
                        entry_price=row.entry_price,
                        current_price=row.entry_price, # Initially same
                        leverage=1,
                        liquidation_price=Decimal("0"),
                        stop_loss=row.stop_loss,
                        take_profit=row.take_profit,
                        trailing_stop_pct=row.trailing_stop_pct,
                        market_condition=None
                    )
                    pos.opened_at = row.opened_at.replace(tzinfo=None) # Simple naive handling
                    self.positions[row.position_uid] = pos
                
                # 4. Restore Trades (Last 50)
                # ... (impl optional for now)

                print(f"✅ DB Restore Complete for {self.user_id}: {len(self.positions)} positions")

        except Exception as e:
            print(f"❌ DB Restore Error: {e}")
            # Fallback to JSON
            self._load_state()

    async def persist(self):
        """Save state to Database"""
        try:
            # 1. Resolve User ID
            user_db_id = None
            async with get_db_context() as db:
                result = await db.execute(select(UserTable).where(UserTable.email == self.user_id))
                user = result.scalars().first()
                if user:
                    user_db_id = user.id
            
            if not user_db_id:
                return

            async with get_db_context() as db:
                # 2. Save Balance
                # Upsert Balance
                bal_result = await db.execute(select(PaperBalanceTable).where(PaperBalanceTable.user_id == user_db_id))
                bal_row = bal_result.scalars().first()
                if bal_row:
                    bal_row.balance = self.balance
                else:
                    new_bal = PaperBalanceTable(user_id=user_db_id, balance=self.balance)
                    db.add(new_bal)
                
                # 3. Save Positions
                # Full Sync: Delete all and re-insert is easiest for consistency, or Upsert.
                # Since positions are volatile, let's trying:
                # Delete existing active positions for user and re-insert. 
                # (Ideally we track IDs, but simpler for now)
                await db.execute(delete(PaperPositionTable).where(PaperPositionTable.user_id == user_db_id))
                
                for key, pos in self.positions.items():
                    db_pos = PaperPositionTable(
                        position_uid=key,
                        user_id=user_db_id,
                        symbol=pos.symbol,
                        side=pos.side.value,
                        quantity=pos.quantity,
                        entry_price=pos.entry_price,
                        stop_loss=pos.stop_loss,
                        take_profit=pos.take_profit,
                        trailing_stop_pct=pos.trailing_stop_pct
                    )
                    db.add(db_pos)

                await db.commit()
                # print(f"💾 Persisted to DB for {self.user_id}")

        except Exception as e:
            print(f"❌ DB Persist Error: {e}")

    def _load_state(self):
        """Load saved state from file (JSON Fallback)"""
        logger.info(f"📂 _load_state called for {self.user_id}, file: {self.state_file}")
        try:
            if not os.path.exists(self.state_file):
                logger.warning(f"⚠️ State file not found for {self.user_id}: {self.state_file}")
                return
                
            with open(self.state_file, 'r') as f:
                state = json.load(f)
            
            self.initial_balance = Decimal(state.get("initial_balance", "10000"))
            self.balance = Decimal(state.get("balance", "10000"))
            self.loan = Decimal(state.get("loan", "0"))
            logger.info(f"✅ Loaded balance for {self.user_id}: balance={self.balance}, initial={self.initial_balance}")
            
            # Load positions
            positions_data = state.get("positions", {})
            for symbol, pos_data in positions_data.items():
                from datetime import datetime
                pos = PaperPosition(
                    symbol=pos_data["symbol"],
                    side=OrderSide(pos_data["side"]),
                    quantity=Decimal(pos_data["quantity"]),
                    entry_price=Decimal(pos_data["entry_price"]),
                    current_price=Decimal(pos_data["current_price"]),
                    leverage=pos_data.get("leverage", 1),
                    liquidation_price=Decimal(pos_data.get("liquidation_price", "0")),
                    stop_loss=Decimal(pos_data["stop_loss"]) if pos_data.get("stop_loss") else None,
                    take_profit=Decimal(pos_data["take_profit"]) if pos_data.get("take_profit") else None,
                    trailing_stop_pct=Decimal(pos_data["trailing_stop_pct"]) if pos_data.get("trailing_stop_pct") else None
                )
                # Restore opened_at
                if pos_data.get("opened_at"):
                    pos.opened_at = datetime.fromisoformat(pos_data["opened_at"])
                self.positions[symbol] = pos
            
            # Load trades history
            trades_data = state.get("trades", [])
            for trade_data in trades_data:
                from datetime import datetime
                trade = PaperTrade(
                    trade_id=trade_data["trade_id"],
                    symbol=trade_data["symbol"],
                    side=OrderSide(trade_data["side"]),
                    quantity=Decimal(trade_data["quantity"]),
                    entry_price=Decimal(trade_data["entry_price"]),
                    exit_price=Decimal(trade_data["exit_price"]),
                    pnl=Decimal(trade_data["pnl"]),
                    pnl_pct=trade_data["pnl_pct"],
                    opened_at=datetime.fromisoformat(trade_data["opened_at"]),
                    closed_at=datetime.fromisoformat(trade_data["closed_at"])
                )
                self.trades.append(trade)
            
            logger.info(f"📊 Paper trading state loaded (JSON) for {self.user_id}: {len(self.positions)} positions, {len(self.trades)} trades")
        except Exception as e:
            logger.error(f"Warning: Could not load paper trading state for {self.user_id}: {e}")

    def update_price(self, symbol: str, price: float):
        """
        Update market price for a symbol and check triggers.
        This is the HEART of the engine.
        """
        from decimal import Decimal
        cp = Decimal(str(price))
        self.prices[symbol] = cp
        
        # Check Pending Orders
        # Iterate copy to allow modification
        for order in self.orders[:]:
            if order.status != OrderStatus.PENDING: continue
            # Case-insensitive symbol check for orders
            if order.symbol.upper() != symbol.upper(): continue
            
            # Check Limit Logic
            triggered = False
            if order.side == OrderSide.BUY:
                 if cp <= order.price: triggered = True
            else:
                 if cp >= order.price: triggered = True
                 
            if triggered:
                 self._fill_order(order, order.price)

        # Check Positions - ONLY for SL/TP triggers
        # Positions use keys like "BTCUSDT_uuid", so we need to find all matching the symbol
        positions_to_close = []
        
        target_sym_upper = symbol.upper()

        for pos_key, pos in self.positions.items():
            # Robust matching: Check if position's symbol matches target (insensitive)
            # This fixes issues where position is "btcusdt" but update is "BTCUSDT"
            if pos.symbol.upper() != target_sym_upper:
                continue

            # DEBUG: Trace matching logic
            print(f"DEBUG_TP_CHECK: Sym={pos.symbol} | CP={cp} | TP={pos.take_profit}")

            # Update current price (ONLY update price, NO other logic)
            pos.current_price = cp

            # Check Triggers - ONLY SL and TP (NO Trailing, NO Healing, NO other auto-close)
            # Liquidation is kept for safety but should never trigger in Spot (liq_price = 0)
            if self._should_trigger_liquidation(pos):
                print(f"💥 LIQUIDATION TRIGGER {pos.symbol}: Price {cp} reached Liq {pos.liquidation_price}")
                positions_to_close.append((pos_key, "LIQUIDATION"))
            elif self._should_trigger_sl(pos):
                pnl_pct = (cp - pos.entry_price) / pos.entry_price * 100
                print(f"🛑 STOP LOSS TRIGGER {pos.symbol}: Price {cp} <= SL {pos.stop_loss} | PnL: {pnl_pct:.2f}%")
                positions_to_close.append((pos_key, "STOP_LOSS"))
            elif self._should_trigger_tp(pos):
                print(f"🎯 TAKE PROFIT TRIGGER {pos.symbol}: Price {cp} >= TP {pos.take_profit}")
                positions_to_close.append((pos_key, "TAKE_PROFIT"))
            else:
                 # Debug why it didn't trigger if TP exists
                 if pos.take_profit:
                     diff = cp - pos.take_profit
                     print(f"DEBUG_TP_FAIL: CP={cp} < TP={pos.take_profit} ? Diff={diff} | Side={pos.side}")
        
        # Close triggered positions
        for pos_key, reason in positions_to_close:
            self._close_position(pos_key, reason)
        
        # Save state after price update
        # Check if we touched any positions for this symbol
        if positions_to_close or any(p.symbol.upper() == target_sym_upper for p in self.positions.values()):
            self._save_state()



    def reset(self, new_balance: float = None):
        """Reset the paper trading account"""
        if new_balance is not None:
            self.initial_balance = Decimal(str(new_balance))
            
        self.balance = self.initial_balance
        self.loan = Decimal("0")
        self.positions.clear()
        self.orders.clear()
        self.trades.clear()
        self.prices.clear()
        self._save_state()

    def get_trade_history(self, limit: int = 50) -> List[Dict]:
        """Return trade history (most recent first)"""
        # Sort by timestamp desc
        # Handle case where trades might be empty
        if not self.trades:
            return []

        # Helper to get timestamp from obj or dict
        def get_ts(x):
            if isinstance(x, dict): return x.get("timestamp", 0)
            return getattr(x, "timestamp", 0)

        sorted_trades = sorted(self.trades, key=get_ts, reverse=True)
        
        results = []
        for t in sorted_trades[:limit]:
            # Serialize
            if hasattr(t, "to_dict"):
                results.append(t.to_dict())
            elif isinstance(t, dict):
                results.append(t)
            else:
                # Fallback for Pydantic models
                try:
                    if hasattr(t, "model_dump"): # v2
                        results.append(t.model_dump())
                    elif hasattr(t, "dict"): # v1
                        results.append(t.dict())
                    else:
                        results.append(vars(t))
                except:
                    results.append(str(t))

        return results


# -----------------------------------------------------------------------------
# MULTI-TENANT ENGINE MANAGER
# -----------------------------------------------------------------------------
_engines: Dict[str, PaperTradingEngine] = {}

def get_paper_engine(user_id: str) -> PaperTradingEngine:
    """Factory method to get or create a paper trading engine for a specific user"""
    if user_id not in _engines:
        # Initialize new engine
        engine = PaperTradingEngine(initial_balance=10000.0)
        engine.set_user_id(user_id)
        # Try to load from DB asynchronously? No, this function is sync.
        # We really need to refactor this to async.
        # For now, it loads from JSON in __init__.
        _engines[user_id] = engine
    return _engines[user_id]

async def get_paper_engine_async(user_id: str) -> PaperTradingEngine:
    """Async factory to get engine and ensure DB state is loaded"""
    if user_id not in _engines:
        engine = PaperTradingEngine(initial_balance=10000.0)
        engine.set_user_id(user_id)
        # Load from DB
        await engine.restore()
        _engines[user_id] = engine
    return _engines[user_id]

# Global instance for backward compatibility (default system user)
paper_engine = get_paper_engine("default")

# Alias for backward compatibility
get_paper_trading_service = get_paper_engine
PaperTradingService = PaperTradingEngine
