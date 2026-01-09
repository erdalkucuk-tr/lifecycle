from typing import Optional
from decimal import Decimal
from pydantic import BaseModel
from fastapi import APIRouter, Depends, Query
from internal.models import TokenData
from routers.auth import get_current_user
from database import get_db_context
from services.live_trading import create_live_trading_service
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         WALLET API ROUTER (LIVE ONLY)                          ║
║              Endpoints for Wallet and Balance Management                     ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
logger = logging.getLogger("wallet-router")
router = APIRouter(prefix="/api/v1/wallet", tags=["Wallet"])
class DepositRequest(BaseModel):
    amount: float
    currency: str = "USDT"
class WithdrawRequest(BaseModel):
    amount: float
    currency: str = "USDT"
    address: Optional[str] = None
@router.get("/balance")
async def get_balance(user: TokenData = Depends(get_current_user)):
    """
    Get user's wallet balance (Exclusively LIVE mode).
    Fetches real-time data from Binance.
    """
    import asyncio
    try:
        async with get_db_context() as db:
            service = await create_live_trading_service(user.user_id, db)
            # PERFORMANCE: Paralel API çağrıları (2x hız artışı)
            all_balances, positions = await asyncio.gather(
                service.get_all_balances(),
                service.get_positions(),
                return_exceptions=True,
            )
            # Handle potential exceptions from gather
            if isinstance(all_balances, Exception):
                logger.error(f"get_all_balances error: {all_balances}")
                all_balances = {}
            if isinstance(positions, Exception):
                logger.error(f"get_positions error: {positions}")
                positions = []
            # --- CALCULATE METRICS ---
            # Base Currency (USDT)
            usdt_info = all_balances.get(
                "USDT",
                {"free": Decimal("0"), "locked": Decimal("0"), "total": Decimal("0")},
            )
            usdt_total = Decimal(str(usdt_info["total"]))
            usdt_free = Decimal(str(usdt_info["free"]))
            usdt_locked = Decimal(str(usdt_info["locked"]))
            # Calculate position metrics
            total_unrealized_pnl = sum(
                Decimal(str(p.get("unrealized_pnl", 0))) for p in positions
            )
            total_position_value = sum(
                Decimal(str(p.get("quantity", 0)))
                * Decimal(str(p.get("current_price", 0)))
                for p in positions
            )  # Gross Notional
            # Equity = Wallet Balance + Unrealized PnL
            equity = usdt_total + total_unrealized_pnl
            # Approx Margin Level (Simplified)
            # If we knew Maintenance Margin, we could calc Margin Level accurately.
            # For now, default to 999 if no positions, or estimate.
            margin_level = 999.0 # TODO: Extract Magic Number to Constant
            return {
                "total_balance": usdt_total,
                "available_balance": usdt_free,
                "reserved_balance": usdt_locked,
                "position_value": abs(total_position_value),
                "equity": equity,
                "free_margin": usdt_free,  # Simplification
                "margin_level": margin_level,
                "currency": "USDT",
                "is_live": True,
                "breakdown": {
                    "cash": usdt_total,
                    "positions": abs(total_position_value),
                    "reserved": usdt_locked,
                    "usable": usdt_free,
                },
                "assets": all_balances,  # Include full asset list for frontend
            }
    except Exception as e:
        logger.error(f"Failed to get balance for {user.user_id}: {e}")
        # Return zero values instead of 500 to keep UI alive
        return {
            "total_balance": 0.0,
            "available_balance": 0.0,
            "reserved_balance": 0.0,
            "position_value": 0.0,
            "equity": 0.0,
            "free_margin": 0.0,
            "margin_level": 0.0,
            "currency": "USDT",
            "is_live": True,
            "breakdown": {
                "cash": 0.0,
                "positions": 0.0,
                "reserved": 0.0,
                "usable": 0.0,
            },
            "assets": {},
        }
@router.get("/positions")
async def get_positions(user: TokenData = Depends(get_current_user)):
    """
    Get all open positions (Exclusively LIVE mode).
    """
    try:
        async with get_db_context() as db:
            service = await create_live_trading_service(user.user_id, db)
            positions_list = await service.get_positions()
            positions = []
            for pos in positions_list:
                positions.append(
                    pos
                    if isinstance(pos, dict)
                    else (pos.to_dict() if hasattr(pos, "to_dict") else pos)
                )
            return {
                "positions": positions,
                "total_positions": len(positions),
                "total_value": Decimal(
                    str(
                        sum(Decimal(str(p.get("quantity", 0))))
                        * Decimal(str(p.get("current_price", 0)))
                        for p in positions
                    )
                ),
                "total_pnl": Decimal(
                    str(
                        sum(Decimal(str(p.get("unrealized_pnl", 0)))) for p in positions
                    )
                ),
                "is_live": True,
            }
    except Exception as e:
        logger.error(f"Failed to fetch positions: {e}")
        return {
            "positions": [],
            "total_positions": 0,
            "total_value": 0,
            "total_pnl": 0,
            "is_live": True,
        }
@router.get("/history")
async def get_transaction_history(
    limit: int = Query(50, le=500), # TODO: Extract Magic Number to Constant
    type: Optional[str] = Query(None, description="deposit, withdraw, trade"),
    user: TokenData = Depends(get_current_user),
):
    """Get wallet transaction history (Exclusively LIVE mode)"""
    try:
        async with get_db_context() as db:
            service = await create_live_trading_service(user.user_id, db)
            trades = await service.get_trade_history(limit=limit)
            transactions = []
            for trade in trades:
                t_data = (
                    trade
                    if isinstance(trade, dict)
                    else (trade.to_dict() if hasattr(trade, "to_dict") else str(trade))
                )
                if isinstance(t_data, dict):
                    transactions.append(
                        {
                            "id": t_data.get("id", str(t_data.get("order_id", ""))),
                            "type": "trade",
                            "symbol": t_data.get("symbol", ""),
                            "side": t_data.get("side", ""),
                            "amount": Decimal(
                                str(Decimal(str(t_data.get("quantity", 0))))
                            ),
                            "price": Decimal(str(Decimal(str(t_data.get("price", 0))))),
                            "value": Decimal(
                                str(Decimal(str(t_data.get("quantity", 0))))
                                * Decimal(str(t_data.get("price", 0)))
                            ),
                            "pnl": (
                                Decimal(str(Decimal(str(t_data.get("pnl", 0)))))
                                if t_data.get("pnl") is not None
                                else 0
                            ),
                            "fee": (
                                Decimal(str(Decimal(str(t_data.get("fee", 0)))))
                                if t_data.get("fee") is not None
                                else 0
                            ),
                            "timestamp": t_data.get("timestamp", ""),
                            "status": "completed",
                        }
                    )
            return {"transactions": transactions, "total": len(transactions)}
    except Exception as e:
        logger.error(f"Failed to fetch history: {e}")
        return {"transactions": [], "total": 0}
@router.post("/deposit")
async def deposit_funds(
    request: DepositRequest, user: TokenData = Depends(get_current_user)
):
    """Deposit funds - DEPRECATED for Live mode (Use Exchange)"""
    return {
        "success": False,
        "message": "Canlı modda doğrudan depozit yapılamaz. Lütfen Binance hesabınıza fon ekleyin.",
    }
@router.post("/withdraw")
async def withdraw_funds(
    request: WithdrawRequest, user: TokenData = Depends(get_current_user)
):
    """Withdraw funds - DEPRECATED for Live mode (Use Exchange)"""
    return {
        "success": False,
        "message": "Canlı modda doğrudan çekim yapılamaz. Lütfen Binance hesabınızdan çekim yapın.",
    }