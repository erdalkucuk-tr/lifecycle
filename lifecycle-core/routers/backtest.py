from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from services.backtesting import run_full_backtest
from routers.auth import get_current_user

router = APIRouter(
    prefix="/api/v1/backtest",
    tags=["backtest"],
    responses={404: {"description": "Not found"}},
)

class BacktestRequest(BaseModel):
    symbol: str
    timeframe: str = "1h"
    days: int = 30
    initial_capital: float = 10000.0
    buy_threshold: float = 0.7
    sell_threshold: float = 0.3
    stop_loss_pct: float = 0.02
    take_profit_pct: float = 0.04

@router.post("/run")
async def start_backtest(
    request: BacktestRequest,
    user: dict = Depends(get_current_user)
):
    """
    Run a backtest simulation based on provided parameters.
    """
    try:
        result = await run_full_backtest(
            symbol=request.symbol,
            timeframe=request.timeframe,
            days=request.days,
            initial_capital=request.initial_capital,
            buy_threshold=request.buy_threshold,
            sell_threshold=request.sell_threshold,
            stop_loss_pct=request.stop_loss_pct,
            take_profit_pct=request.take_profit_pct
        )
        
        if not result:
            raise HTTPException(status_code=400, detail="Backtest failed or no data found")

        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
