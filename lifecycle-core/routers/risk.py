from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
from pydantic import BaseModel

from services.risk_service import get_risk_service, RiskService
from services.paper_trading import get_paper_trading_service, PaperTradingService
from routers.auth import get_current_user

router = APIRouter(
    prefix="/api/v1/risk",
    tags=["risk"],
    responses={404: {"description": "Not found"}},
)

class PositionSizeRequest(BaseModel):
    account_balance: float
    risk_per_trade_pct: float
    entry_price: float
    stop_loss_price: float

@router.get("/metrics")
async def get_risk_metrics(
    user: dict = Depends(get_current_user),
    risk_service: RiskService = Depends(get_risk_service),
    paper_service: PaperTradingService = Depends(get_paper_trading_service)
):
    """
    Get current portfolio risk metrics
    """
    portfolio = await paper_service.get_portfolio(user["sub"])
    positions = await paper_service.get_active_positions(user["sub"])
    
    # Convert positions to dict format expected by risk service if they are objects
    pos_list = [p.dict() if hasattr(p, 'dict') else p for p in positions]
    
    balance = portfolio.balance
    equity = portfolio.equity
    
    metrics = await risk_service.calculate_portfolio_risk(pos_list, balance, equity)
    return {"success": True, "data": metrics}

@router.post("/calculator")
async def calculate_size(
    request: PositionSizeRequest,
    user: dict = Depends(get_current_user),
    risk_service: RiskService = Depends(get_risk_service)
):
    """
    Calculate position size based on risk
    """
    result = await risk_service.calculate_position_size(
        request.account_balance,
        request.risk_per_trade_pct,
        request.entry_price,
        request.stop_loss_price
    )
    return {"success": True, "data": result}
