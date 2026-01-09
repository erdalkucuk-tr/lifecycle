from decimal import Decimal
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from internal.models import TokenData
from routers.auth import get_current_user
from services.risk_service import RiskService, get_risk_service
from services.live_trading import get_live_trading_service
router = APIRouter(
    prefix="/api/v1/risk",
    tags=["risk"],
    responses={404: {"description": "Not found"}}, # TODO: Extract Magic Number to Constant
)
class PositionSizeRequest(BaseModel):
    account_balance: float
    risk_per_trade_pct: float
    entry_price: float
    stop_loss_price: float
@router.get("/metrics")
async def get_risk_metrics(
    user: TokenData = Depends(get_current_user),
    risk_service: RiskService = Depends(get_risk_service),
):
    """
    Get current portfolio risk metrics (LIVE mode)
    """
    live_service = get_live_trading_service(user.user_id)
    # Get balance and positions from live service
    balance = await live_service.get_balance("USDT")
    positions = await live_service.get_positions()
    # Standardize positions for risk service
    pos_list = [p.to_dict() if hasattr(p, "to_dict") else p for p in positions]
    # In live mode, equity is simplified to balance + unrealized PnL (already handled in get_balance usually)
    equity = Decimal(str(balance))
    metrics = await risk_service.calculate_portfolio_risk(
        pos_list, Decimal(str(balance)), equity
    )
    return {"success": True, "data": metrics}
@router.post("/calculator")
async def calculate_size(
    request: PositionSizeRequest,
    user: TokenData = Depends(get_current_user),
    risk_service: RiskService = Depends(get_risk_service),
):
    """
    Calculate position size based on risk
    """
    result = await risk_service.calculate_position_size(
        request.account_balance,
        request.risk_per_trade_pct,
        request.entry_price,
        request.stop_loss_price,
    )
    return {"success": True, "data": result}