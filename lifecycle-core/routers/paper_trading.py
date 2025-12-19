"""
Paper Trading API Router
Provides endpoints for simulated trading
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict
from decimal import Decimal
import os
import json

from services.paper_trading import paper_engine, get_paper_engine, _engines
from routers.auth import get_current_user, TokenData
import redis.asyncio as aioredis
from constants import (
    REDIS_URL, REDIS_CHANNEL_EXECUTIONS, REDIS_CHANNEL_USER_UPDATES
)

router = APIRouter(prefix="/api/v1/paper", tags=["paper-trading"])
import json

async def publish_paper_event(event_type: str, data: Dict):
    """Publish paper trading event to Redis to trigger frontend update"""
    try:
        redis = aioredis.from_url(REDIS_URL, decode_responses=True)
        message = json.dumps({"type": event_type, "data": data})
        
        # Publish to USER_UPDATES to trigger general refresh (invalidation)
        await redis.publish(REDIS_CHANNEL_USER_UPDATES, message)
        
        # Also publish to EXECUTIONS for completeness
        if "order" in event_type.lower() or "position" in event_type.lower():
             await redis.publish(REDIS_CHANNEL_EXECUTIONS, message)
        
        await redis.close()
    except Exception as e:
        print(f"Redis publish error: {e}")

# =============================================================================
# BOT STATE MANAGEMENT (User-Level) - MUST BE BEFORE ENDPOINTS
# =============================================================================
_BOT_STATE_FILE = "/app/data/bot_states.json"
_user_bot_states: Dict[str, bool] = {}

def _load_bot_states():
    """Load bot states from file"""
    global _user_bot_states
    try:
        if os.path.exists(_BOT_STATE_FILE):
            with open(_BOT_STATE_FILE, 'r') as f:
                _user_bot_states = json.load(f)
            print(f"🤖 [BotState] Loaded {len(_user_bot_states)} bot states from file")
        else:
            _user_bot_states = {}
            print(f"🤖 [BotState] No existing bot states file, starting fresh")
    except Exception as e:
        print(f"Warning: Could not load bot states: {e}")
        _user_bot_states = {}

def _save_bot_states():
    global _user_bot_states
    try:
        os.makedirs(os.path.dirname(_BOT_STATE_FILE), exist_ok=True)
        with open(_BOT_STATE_FILE, 'w') as f:
            json.dump(_user_bot_states, f)
    except Exception as e:
        print(f"Warning: Could not save bot states: {e}")

# Load bot states on module import
_load_bot_states()

def set_bot_status(user_email: str, is_running: bool) -> None:
    """Set bot status for a user - helper for WebSocket handlers"""
    global _user_bot_states
    _user_bot_states[user_email] = is_running
    _save_bot_states()


class OpenPositionRequest(BaseModel):
    symbol: str
    side: str  # BUY or SELL
    quantity: float
    leverage: int = 1
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None


class UpdatePriceRequest(BaseModel):
    symbol: str
    price: float


@router.get("/portfolio")
async def get_portfolio(user: TokenData = Depends(get_current_user)):
    """Get paper trading portfolio state"""
    engine = get_paper_engine(user.email)
    return engine.get_portfolio()


@router.get("/positions")
async def get_positions(user: TokenData = Depends(get_current_user)):
    """Get all open paper positions"""
    engine = get_paper_engine(user.email)
    return {
        "positions": engine.get_positions(),
        "count": len(engine.positions)
    }


@router.get("/trades")
async def get_trades(limit: int = 50, user: TokenData = Depends(get_current_user)):
    """Get paper trade history"""
    engine = get_paper_engine(user.email)
    return {
        "trades": engine.get_trade_history(limit=limit),
        "count": len(engine.trades)
    }


@router.get("/orders")
async def get_orders(user: TokenData = Depends(get_current_user)):
    """Get active/pending paper orders"""
    engine = get_paper_engine(user.email)
    return {
        "orders": [o.to_dict() for o in engine.orders if o.status.value == "PENDING"],
        "count": len([o for o in engine.orders if o.status.value == "PENDING"])
    }


@router.get("/stats")
async def get_performance_stats(user: TokenData = Depends(get_current_user)):
    """Get paper trading performance statistics"""
    engine = get_paper_engine(user.email)
    return engine.get_performance_stats()
@router.post("/position/open")
async def open_position(request: OpenPositionRequest, user: TokenData = Depends(get_current_user)):

    """
    Open a new paper position
    
    Example:
    {
        "symbol": "BTCUSDT",
        "side": "BUY",
        "quantity": 0.01,
        "leverage": 10,
        "stop_loss": 95000,
        "take_profit": 105000
    }
    """
    engine = get_paper_engine(user.email)
    
    # Risk Check: Max 5% of balance for Manual Trades
    symbol_upper = request.symbol.upper()
    current_price = engine.prices.get(symbol_upper)
    
    if current_price:
        from decimal import Decimal
        dq = Decimal(str(request.quantity))
        val = dq * current_price
        limit = engine.balance * Decimal("0.05")
        
        if val > limit:
             raise HTTPException(status_code=400, detail=f"Risk Limit: Trade value (${val:.2f}) exceeds 5% of balance (${limit:.2f})")

    result = engine.place_order(
        symbol=symbol_upper,
        side=request.side.upper(),
        quantity=request.quantity,
        order_type="MARKET", # Default to Market for explicit "Entry"
        leverage=request.leverage,
        stop_loss=request.stop_loss,
        take_profit=request.take_profit
    )
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    # Persist to DB
    await engine.persist()

    # Trigger Real-time update
    await publish_paper_event("ORDER_UPDATE", result)
    
    return result


@router.post("/position/close/{symbol}")
async def close_position(symbol: str, user: TokenData = Depends(get_current_user)):
    """Close an open paper position"""
    engine = get_paper_engine(user.email)
    result = engine.close_position(symbol.upper())
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    # Persist to DB
    await engine.persist()

    # Trigger Real-time update
    await publish_paper_event("POSITION_UPDATE", result)
    
    return result


@router.post("/price/update")
async def update_price(request: UpdatePriceRequest):
    """
    Update current market price for a symbol
    This triggers stop loss / take profit checks.
    Updates ALL active engines.
    """
    # This is a system call, or test call. Update all engines.
    from services.paper_trading import _engines
    for engine in _engines.values():
        engine.update_price(request.symbol.upper(), request.price)
        
    return {"success": True, "symbol": request.symbol.upper(), "price": request.price}

class ResetRequest(BaseModel):
    balance: Optional[float] = None


@router.post("/reset")
async def reset_account(request: Optional[ResetRequest] = None, user: TokenData = Depends(get_current_user)):
    """Reset paper trading account to initial state"""
    global _user_bot_states
    
    engine = get_paper_engine(user.email)
    new_bal = request.balance if request else None
    engine.reset(new_balance=new_bal)
    
    # Persist to DB
    await engine.persist()

    # Stop bot on reset
    _user_bot_states[user.email] = False
    _save_bot_states()

    # Reset Analysis Logs and Stats (UI cleanup)
    try:
        from services.admin_utils import clear_analysis_logs
        from services.scheduler import reset_analysis_stats
        await clear_analysis_logs()  # Clear all analysis logs on reset (Async)
        reset_analysis_stats()  # Clear the 590 scanned symbols counter
    except Exception as e:
        print(f"Warning: Could not clear logs/stats: {e}")
    
    return {
        "success": True,
        "message": "Paper trading account reset",
        "balance": float(engine.balance),
        "bot_stopped": True
    }


class SetBalanceRequest(BaseModel):
    balance: float


@router.post("/balance")
async def set_balance(request: SetBalanceRequest, user: TokenData = Depends(get_current_user)):
    """Set paper trading balance to a custom value"""
    if request.balance <= 0:
        raise HTTPException(status_code=400, detail="Balance must be positive")
    
    engine = get_paper_engine(user.email)
    engine.balance = Decimal(str(request.balance))
    engine.initial_balance = Decimal(str(request.balance))
    
    # Save state to persist across restarts
    await engine.persist()
    
    return {
        "success": True,
        "message": f"Paper trading balance set to {request.balance} USDT",
        "balance": float(engine.balance)
    }


class MarginTransactionRequest(BaseModel):
    amount: float


@router.post("/margin/borrow")
async def margin_borrow(request: MarginTransactionRequest, user: TokenData = Depends(get_current_user)):
    """Borrow funds for margin trading"""
    engine = get_paper_engine(user.email)
    result = engine.borrow(request.amount)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/margin/repay")
async def margin_repay(request: MarginTransactionRequest, user: TokenData = Depends(get_current_user)):
    """Repay margin loan"""
    engine = get_paper_engine(user.email)
    result = engine.repay(request.amount)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


class TradingModeRequest(BaseModel):
    mode: str  # "PAPER" or "LIVE"


# Trading mode state file (stored in /app/data which is a Docker volume)
import os
import json
_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(_DATA_DIR, exist_ok=True)  # Ensure directory exists
_MODE_STATE_FILE = os.path.join(_DATA_DIR, "trading_mode.json")


def _load_trading_mode() -> Dict[str, str]:
    """Load trading mode from file"""
    try:
        if os.path.exists(_MODE_STATE_FILE):
            with open(_MODE_STATE_FILE, 'r') as f:
                data = json.load(f)
                return data.get("modes", {})
    except Exception as e:
        print(f"Warning: Could not load trading mode: {e}")
    return {}


def _save_trading_mode(modes: Dict[str, str]):
    """Save trading mode to file"""
    try:
        with open(_MODE_STATE_FILE, 'w') as f:
            json.dump({"modes": modes}, f)
    except Exception as e:
        print(f"Warning: Could not save trading mode: {e}")



# Global trading mode state - load from file on startup
_user_trading_modes = _load_trading_mode()

# Market Type State (SPOT vs FUTURES)
_MARKET_TYPE_FILE = os.path.join(_DATA_DIR, "market_types.json")

def _load_market_types() -> Dict[str, str]:
    try:
        if os.path.exists(_MARKET_TYPE_FILE):
             with open(_MARKET_TYPE_FILE, 'r') as f:
                 data = json.load(f)
                 return data.get("types", {})
    except Exception as e:
        print(f"Warning: Could not load market types: {e}")
    return {}

def _save_market_types(types: Dict[str, str]):
    try:
        with open(_MARKET_TYPE_FILE, 'w') as f:
            json.dump({"types": types}, f)
    except Exception as e:
        print(f"Warning: Could not save market types: {e}")

_user_market_types = _load_market_types()

class MarketTypeRequest(BaseModel):
    market_type: str # "SPOT" or "FUTURES"



@router.get("/mode")
async def get_trading_mode(user: TokenData = Depends(get_current_user)):
    """Check current trading mode (PAPER or LIVE) for the user"""
    global _user_trading_modes
    
    # Default to PAPER if not set
    mode = _user_trading_modes.get(user.email, "PAPER")
    
    engine = get_paper_engine(user.email)
    
    return {
    "mode": mode,
        "market_type": _user_market_types.get(user.email, "SPOT"),
        "is_simulation": mode == "PAPER",
        "description": "Simulated trading" if mode == "PAPER" else "LIVE trading",
        "initial_balance": float(engine.initial_balance) if mode == "PAPER" else None
    }


@router.post("/mode")
async def set_trading_mode(request: TradingModeRequest, user: TokenData = Depends(get_current_user)):
    """
    Switch between PAPER (simulation) and LIVE (real money) trading mode.
    """
    global _user_trading_modes
    
    mode = request.mode.upper()
    
    if mode not in ["PAPER", "LIVE"]:
        raise HTTPException(status_code=400, detail="Invalid mode. Use 'PAPER' or 'LIVE'")
    
    old_mode = _user_trading_modes.get(user.email, "PAPER")
    _user_trading_modes[user.email] = mode
    
    # Save to file for persistence
    _save_trading_mode(_user_trading_modes)
    
    return {
        "success": True,
        "previous_mode": old_mode,
        "current_mode": mode,
        "is_simulation": mode == "PAPER",
        "message": f"Trading mode changed from {old_mode} to {mode} for {user.email}",
        "warning": "⚠️ LIVE mode enabled!" if mode == "LIVE" else None
    }

@router.post("/market_type")
async def set_market_type(request: MarketTypeRequest, user: TokenData = Depends(get_current_user)):
    """Set market type (SPOT or FUTURES)"""
    global _user_market_types
    mtype = request.market_type.upper()
    
    if mtype not in ["SPOT", "FUTURES"]:
         raise HTTPException(status_code=400, detail="Invalid market type. Use 'SPOT' or 'FUTURES'")
         
    _user_market_types[user.email] = mtype
    _save_market_types(_user_market_types)
    
    return {"success": True, "market_type": mtype}

def get_current_market_type(user_email: str = None) -> str:
    global _user_market_types
    if not user_email: return "SPOT"
    return _user_market_types.get(user_email, "SPOT")


def is_simulation_mode(user_email: str = None) -> bool:
    """Helper function to check if we're in simulation mode"""
    global _user_trading_modes
    if not user_email: 
        return True # Default safe
    return _user_trading_modes.get(user_email, "PAPER") == "PAPER"


def get_current_mode(user_email: str = None) -> str:
    """Helper function to get current trading mode"""
    global _user_trading_modes
    if not user_email: return "PAPER"
    return _user_trading_modes.get(user_email, "PAPER")

# =============================================================================
# BOT CONTROL ENDPOINTS
# =============================================================================


@router.get("/bot/status")
async def get_bot_status(user: TokenData = Depends(get_current_user)):
    """Get current bot running status for user"""
    global _user_bot_states
    is_running = _user_bot_states.get(user.email, False)
    return {
        "user": user.email,
        "is_running": is_running,
        "status": "RUNNING" if is_running else "STOPPED"
    }


@router.post("/bot/start")
async def start_bot(user: TokenData = Depends(get_current_user)):
    """Start the autonomous trading bot for user"""
    global _user_bot_states
    _user_bot_states[user.email] = True
    _save_bot_states()
    return {
        "success": True,
        "message": "Bot started",
        "is_running": True
    }


@router.post("/bot/stop")
async def stop_bot(user: TokenData = Depends(get_current_user)):
    """Stop the autonomous trading bot for user"""
    global _user_bot_states
    _user_bot_states[user.email] = False
    _save_bot_states()
    return {
        "success": True,
        "message": "Bot stopped",
        "is_running": False
    }


def is_bot_running(user_email: str = None) -> bool:
    """Helper function to check if bot is running for a user"""
    global _user_bot_states
    if not user_email:
        return False
    return _user_bot_states.get(user_email, False)


def is_any_bot_running() -> bool:
    """Check if any user has their bot running"""
    global _user_bot_states
    return any(_user_bot_states.values())

def set_bot_status(user_email: str, is_running: bool) -> bool:
    """Helper to set bot status from internal calls (e.g. WebSocket)"""
    global _user_bot_states
    _user_bot_states[user_email] = is_running
    _save_bot_states()
    return is_running


async def reset_paper_trading(user_email: str, balance: float = None) -> dict:
    """
    Reset paper trading account - callable from WebSocket handler.
    This is a helper function that mirrors the /reset endpoint logic.
    """
    from constants import DEFAULT_SIMULATION_BALANCE
    if balance is None:
        balance = DEFAULT_SIMULATION_BALANCE
    import asyncio
    global _user_bot_states
    
    engine = get_paper_engine(user_email)
    engine.reset(new_balance=balance)
    
    # Stop bot on reset (do this first, it's fast)
    _user_bot_states[user_email] = False
    _save_bot_states()
    
    # Save state to file (fast, synchronous)
    engine._save_state()
    
    # Get balance before async operations
    final_balance = float(engine.balance)
    
    # Run DB persist and cleanup in background (don't block response)
    async def background_cleanup():
        try:
            await engine.persist()
        except Exception as e:
            print(f"Warning: DB persist failed: {e}")
        
        try:
            from routers.admin import clear_analysis_logs
            from services.scheduler import reset_analysis_stats
            await clear_analysis_logs()
            reset_analysis_stats()
        except Exception as e:
            print(f"Warning: Could not clear logs/stats: {e}")
    
    # Fire and forget - don't wait for DB operations
    asyncio.create_task(background_cleanup())
    
    return {
        "success": True,
        "message": "Paper trading account reset",
        "balance": final_balance,
        "bot_stopped": True
    }
