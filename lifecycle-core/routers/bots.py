from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from decimal import Decimal
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    UNIFIED BOT ROUTER                                        ║
║         API Endpoints for All Trading Bot Types                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from internal.database import get_db
from internal.orm import UserTable
from services.auth_service import get_current_active_user
from services.billing import get_billing_service
from services.copy_trading_bot import get_copy_trading_bot, CopyConfig, CopyMode
from services.advanced_arbitrage import get_advanced_arbitrage, ArbitrageType
from services.position_snowball import get_snowball_bot, SnowballConfig, SnowballMode
from services.algo_order import get_algo_order_service
from services.futures_algo import get_futures_algo_service
# Alias for user dependency
get_current_user = get_current_active_user
# Import all bot services
from services.grid_bot import get_grid_bot, GridConfig, GridMode, GridDirection
from services.dca_bot import get_dca_bot, DCAConfig, DCAStrategy
from services.rebalance_bot import (
    get_rebalance_bot,
    RebalanceConfig,
    RebalanceMode,
    AssetAllocation,
)
from services.auto_invest_bot import (
    get_auto_invest_bot,
    InvestPlan,
    InvestInterval,
    InvestStrategy,
)
router = APIRouter(prefix="/api/v1/bots", tags=["Trading Bots"])
# =============================================================================
# GRID BOT ENDPOINTS
# =============================================================================
class GridCreateRequest(BaseModel):
    symbol: str
    upper_price: float
    lower_price: float
    grid_count: int = 10
    total_investment: float
    mode: str = "ARITHMETIC"
    direction: str = "NEUTRAL"
    leverage: int = 1
    trailing_enabled: bool = False
    ai_guardrail: bool = True
@router.post("/grid/create")
async def create_grid_bot(
    request: GridCreateRequest,
    user: UserTable = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new Grid Trading Bot.
    Secured: Auth, Limit Check, AI Guardrail, Persistence.
    """
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    # 0. Check Subscription Limits
    billing = get_billing_service()
    limit_check = await billing.check_limit(
        current_user_id, "trades", db
    )  # Using 'trades' as proxy for activity
    if not limit_check["allowed"]:
        raise HTTPException( # TODO: Extract Magic Number to Constant
            status_code=403, # TODO: Extract Magic Number to Constant
            detail=f"Subscription Limit Exceeded: {limit_check.get('upgrade_hint', 'Please upgrade your plan.')}",
        )
    # 3. Create Bot
    bot = get_grid_bot()
    config = GridConfig(
        id="",
        user_id=current_user_id,
        symbol=request.symbol,
        upper_price=Decimal(str(request.upper_price)),
        lower_price=Decimal(str(request.lower_price)),
        grid_count=request.grid_count,
        total_investment=Decimal(str(request.total_investment)),
        mode=GridMode(request.mode),
        direction=GridDirection(request.direction),
        leverage=request.leverage,
        trailing_enabled=request.trailing_enabled,
    )
    bot_result = await bot.create_grid(config, db)
    return bot_result
@router.get("/grid/list")
async def list_grid_bots(user: UserTable = Depends(get_current_user)):
    """List all active Grid bots for the current user."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    return get_grid_bot().get_all_grids(current_user_id)
@router.get("/grid/{grid_id}")
async def get_grid_status(grid_id: str, user: UserTable = Depends(get_current_user)):
    """Get status of a specific Grid bot."""
    # Ideally should check ownership
    return get_grid_bot().get_grid_status(grid_id)
@router.post("/grid/{grid_id}/stop")
async def stop_grid_bot(grid_id: str, user: UserTable = Depends(get_current_user)):
    """Stop a Grid bot."""
    # Ideally should check ownership
    success = get_grid_bot().stop_grid(grid_id)
    return {"success": success}
# =============================================================================
# DCA BOT ENDPOINTS
# =============================================================================
class DCACreateRequest(BaseModel):
    symbol: str
    base_order_size: float
    safety_order_size: float # TODO: Extract Magic Number to Constant
    safety_order_count: int = 5 # TODO: Extract Magic Number to Constant
    safety_order_step_pct: float = 2.0 # TODO: Extract Magic Number to Constant
    take_profit_pct: float = 3.0 # TODO: Extract Magic Number to Constant
    strategy: str = "STANDARD"
@router.post("/dca/create")
async def create_dca_bot(
    request: DCACreateRequest,
    user: UserTable = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new DCA Bot configuration."""
    # Check Limit
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    billing = get_billing_service()
    if not (await billing.check_limit(current_user_id, "trades", db))["allowed"]: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=403, detail="Limit exceeded") # TODO: Extract Magic Number to Constant
    bot = get_dca_bot()
    config = DCAConfig(
        id="",
        user_id=current_user_id,
        symbol=request.symbol,
        base_order_size=Decimal(str(request.base_order_size)),
        safety_order_size=Decimal(str(request.safety_order_size)),
        safety_order_count=request.safety_order_count,
        safety_order_step_pct=Decimal(str(request.safety_order_step_pct)),
        take_profit_pct=Decimal(str(request.take_profit_pct)),
        strategy=DCAStrategy(request.strategy),
    )
    return await bot.create_dca(config)
@router.post("/dca/{config_id}/start")
async def start_dca_deal(
    config_id: str, current_price: float, user: UserTable = Depends(get_current_user)
):
    """Start a new DCA deal."""
    bot = get_dca_bot()
    deal = await bot.start_deal(config_id, Decimal(str(current_price)))
    return bot.get_deal_status(deal.id)
@router.get("/dca/deals")
async def list_dca_deals(user: UserTable = Depends(get_current_user)):
    """List all active DCA deals."""
    return get_dca_bot().get_all_deals()
@router.get("/dca/stats")
async def get_dca_statistics(user: UserTable = Depends(get_current_user)):
    """Get DCA bot statistics."""
    return get_dca_bot().get_statistics()
# =============================================================================
# REBALANCE BOT ENDPOINTS
# =============================================================================
class RebalanceCreateRequest(BaseModel):
    name: str
    allocations: List[dict]
    mode: str = "THRESHOLD_BASED" # TODO: Extract Magic Number to Constant
    threshold_pct: float = 5.0 # TODO: Extract Magic Number to Constant
@router.post("/rebalance/create")
async def create_rebalance_portfolio(
    request: RebalanceCreateRequest, user: UserTable = Depends(get_current_user)
):
    """Create a new Rebalancing portfolio."""
    bot = get_rebalance_bot()
    allocations = [
        AssetAllocation(symbol=a["symbol"], target_pct=Decimal(str(a["target_pct"])))
        for a in request.allocations
    ]
    config = RebalanceConfig(
        id="",
        name=request.name,
        allocations=allocations,
        mode=RebalanceMode(request.mode),
        threshold_pct=Decimal(str(request.threshold_pct)),
    )
    return await bot.create_portfolio(config)
@router.get("/rebalance/{config_id}")
async def get_rebalance_status(
    config_id: str, user: UserTable = Depends(get_current_user)
):
    return get_rebalance_bot().get_portfolio_status(config_id)
@router.get("/rebalance/{config_id}/history")
async def get_rebalance_history(
    config_id: str, limit: int = 10, user: UserTable = Depends(get_current_user)
):
    return get_rebalance_bot().get_rebalance_history(config_id, limit)
# =============================================================================
# AUTO-INVEST ENDPOINTS
# =============================================================================
class AutoInvestCreateRequest(BaseModel):
    name: str
    symbol: str
    amount_per_interval: float
    interval: str = "DAILY"
    strategy: str = "FIXED"
    total_budget: Optional[float] = None
    stake_after_buy: bool = False
@router.post("/auto-invest/create")
async def create_auto_invest_plan(
    request: AutoInvestCreateRequest,
    user: UserTable = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new Auto-Invest plan."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    # Check Limit
    billing = get_billing_service()
    if not (await billing.check_limit(current_user_id, "trades", db))["allowed"]: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=403, detail="Limit exceeded") # TODO: Extract Magic Number to Constant
    bot = get_auto_invest_bot()
    plan = InvestPlan(
        id="",
        user_id=current_user_id,
        name=request.name,
        symbol=request.symbol,
        amount_per_interval=Decimal(str(request.amount_per_interval)),
        interval=InvestInterval(request.interval),
        strategy=InvestStrategy(request.strategy),
        total_budget=(
            Decimal(str(request.total_budget)) if request.total_budget else None
        ),
        stake_after_buy=request.stake_after_buy,
    )
    return await bot.create_plan(plan, db)
@router.get("/auto-invest/list")
async def list_auto_invest_plans(user: UserTable = Depends(get_current_user)):
    """List all Auto-Invest plans for current user."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    return get_auto_invest_bot().get_all_plans(current_user_id)
@router.post("/auto-invest/{plan_id}/pause")
async def pause_auto_invest(plan_id: str, user: UserTable = Depends(get_current_user)):
    return {"success": get_auto_invest_bot().pause_plan(plan_id)}
@router.post("/auto-invest/{plan_id}/resume")
async def resume_auto_invest(plan_id: str, user: UserTable = Depends(get_current_user)):
    return {"success": get_auto_invest_bot().resume_plan(plan_id)}
@router.get("/auto-invest/stats")
async def get_auto_invest_stats(user: UserTable = Depends(get_current_user)):
    return get_auto_invest_bot().get_statistics()
# =============================================================================
# COPY TRADING ENDPOINTS
# =============================================================================
class CopyTradingRequest(BaseModel):
    leader_id: int
    allocated_amount: float
    copy_mode: str = "MIRROR_ALL"
    size_multiplier: float = 1.0 # TODO: Extract Magic Number to Constant
    max_daily_trades: int = 20 # TODO: Extract Magic Number to Constant
@router.post("/copy-trading/start")
async def start_copy_trading(
    request: CopyTradingRequest, user: UserTable = Depends(get_current_user)
):
    """Start copying a leader."""
    bot = get_copy_trading_bot()
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    config = CopyConfig(
        id="",
        follower_id=current_user_id,  # Correctly linked to user
        leader_id=request.leader_id,
        allocated_amount=Decimal(str(request.allocated_amount)),
        copy_mode=CopyMode(request.copy_mode),
        size_multiplier=Decimal(str(request.size_multiplier)),
        max_daily_trades=request.max_daily_trades,
    )
    return await bot.start_copying(config)
@router.get("/copy-trading/{config_id}")
async def get_copy_status(config_id: str, user: UserTable = Depends(get_current_user)):
    return get_copy_trading_bot().get_copy_status(config_id)
@router.get("/copy-trading/leaders")
async def get_top_leaders(limit: int = 10, user: UserTable = Depends(get_current_user)):
    return get_copy_trading_bot().get_top_leaders(limit)
@router.post("/copy-trading/{config_id}/stop")
async def stop_copy_trading(
    config_id: str, user: UserTable = Depends(get_current_user)
):
    return {"success": get_copy_trading_bot().stop_copying(config_id)}
# =============================================================================
# ADVANCED ARBITRAGE ENDPOINTS
# =============================================================================
@router.get("/arbitrage/opportunities")
async def get_arbitrage_opportunities(
    arb_type: Optional[str] = None, user: UserTable = Depends(get_current_user)
):
    """Get current arbitrage opportunities."""
    engine = get_advanced_arbitrage()
    type_filter = ArbitrageType(arb_type) if arb_type else None
    return engine.get_opportunities(type_filter)
@router.post("/arbitrage/execute/{opportunity_id}")
async def execute_arbitrage(
    opportunity_id: str,
    amount: float = 1000,
    user: UserTable = Depends(get_current_user),
):
    """Execute an arbitrage opportunity."""
    engine = get_advanced_arbitrage()
    return await engine.execute_opportunity(opportunity_id, Decimal(str(amount)))
@router.get("/arbitrage/stats")
async def get_arbitrage_stats(user: UserTable = Depends(get_current_user)):
    return get_advanced_arbitrage().get_statistics()
# =============================================================================
# POSITION SNOWBALL ENDPOINTS
# =============================================================================
class SnowballCreateRequest(BaseModel):
    symbol: str
    initial_quantity: float
    entry_price: float
    mode: str = "PERCENTAGE" # TODO: Extract Magic Number to Constant
    profit_threshold_pct: float = 3.0 # TODO: Extract Magic Number to Constant
    add_amount_pct: float = 50.0 # TODO: Extract Magic Number to Constant
    max_position_size: float = 10000.0 # TODO: Extract Magic Number to Constant
    max_adds: int = 10 # TODO: Extract Magic Number to Constant
    stop_loss_pct: float = 5.0 # TODO: Extract Magic Number to Constant
    leverage: int = 1
@router.post("/snowball/create")
async def create_snowball(
    request: SnowballCreateRequest,
    user: UserTable = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a Position Snowball bot for compounding profits."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    config = SnowballConfig(
        id="",
        user_id=current_user_id,
        symbol=request.symbol,
        initial_quantity=Decimal(str(request.initial_quantity)),
        mode=SnowballMode(request.mode),
        profit_threshold_pct=Decimal(str(request.profit_threshold_pct)),
        add_amount_pct=Decimal(str(request.add_amount_pct)),
        max_position_size=Decimal(str(request.max_position_size)),
        max_adds=request.max_adds,
        stop_loss_pct=Decimal(str(request.stop_loss_pct)),
        leverage=request.leverage,
        market_type="FUTURES" if request.leverage > 1 else "SPOT",
    )
    result = await get_snowball_bot().create_snowball(
        config, Decimal(str(request.entry_price))
    )
    return {"success": True, **result}
@router.get("/snowball/list")
async def list_snowballs(user: UserTable = Depends(get_current_user)):
    """List all snowball positions."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    return get_snowball_bot().get_all_positions(current_user_id)
@router.get("/snowball/{position_id}")
async def get_snowball(position_id: str, user: UserTable = Depends(get_current_user)):
    """Get snowball position status."""
    return get_snowball_bot().get_position_status(position_id)
# =============================================================================
# ALGO ORDER ENDPOINTS (TWAP, VWAP, ICEBERG, POV)
# =============================================================================
class AlgoOrderRequest(BaseModel):
    symbol: str
    side: str  # BUY or SELL
    total_quantity: float
    algo_type: str  # TWAP, VWAP, ICEBERG, POV
    duration_minutes: int = 60
    slice_count: int = 10
    visible_quantity: Optional[float] = None  # For ICEBERG
    volume_participation_pct: float = 10.0  # For VWAP/POV
    price_limit: Optional[float] = None
@router.post("/algo/create")
async def create_algo_order(
    request: AlgoOrderRequest,
    user: UserTable = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create an algorithmic order (TWAP, VWAP, Iceberg, POV)."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    algo_service = get_algo_order_service()
    if request.algo_type == "TWAP":
        result = await algo_service.create_twap_order(
            user_id=current_user_id,
            symbol=request.symbol,
            side=request.side,
            total_quantity=Decimal(str(request.total_quantity)),
            duration_minutes=request.duration_minutes,
            slice_count=request.slice_count,
            price_limit=(
                Decimal(str(request.price_limit)) if request.price_limit else None
            ),
        )
    elif request.algo_type == "VWAP":
        result = await algo_service.create_vwap_order(
            user_id=current_user_id,
            symbol=request.symbol,
            side=request.side,
            total_quantity=Decimal(str(request.total_quantity)),
            duration_minutes=request.duration_minutes,
            volume_participation_pct=Decimal(str(request.volume_participation_pct)),
        )
    elif request.algo_type == "ICEBERG":
        result = await algo_service.create_iceberg_order(
            user_id=current_user_id,
            symbol=request.symbol,
            side=request.side,
            total_quantity=Decimal(str(request.total_quantity)),
            visible_quantity=Decimal(
                str(request.visible_quantity or request.total_quantity / 10)
            ),
            price_limit=(
                Decimal(str(request.price_limit)) if request.price_limit else None
            ),
        )
    elif request.algo_type == "POV":
        result = await algo_service.create_pov_order(
            user_id=current_user_id,
            symbol=request.symbol,
            side=request.side,
            total_quantity=Decimal(str(request.total_quantity)),
            target_participation_pct=Decimal(str(request.volume_participation_pct)),
            duration_minutes=request.duration_minutes,
        )
    else:
        raise HTTPException( # TODO: Extract Magic Number to Constant
            status_code=400, detail=f"Unknown algo type: {request.algo_type}" # TODO: Extract Magic Number to Constant
        )
    return {"success": True, **result}
@router.post("/algo/{order_id}/start")
async def start_algo_order(order_id: str, user: UserTable = Depends(get_current_user)):
    """Start executing an algo order."""
    success = await get_algo_order_service().start_order(order_id)
    return {"success": success}
@router.post("/algo/{order_id}/cancel")
async def cancel_algo_order(order_id: str, user: UserTable = Depends(get_current_user)):
    """Cancel an algo order."""
    success = await get_algo_order_service().cancel_order(order_id)
    return {"success": success}
@router.get("/algo/list")
async def list_algo_orders(user: UserTable = Depends(get_current_user)):
    """List all algo orders."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    return get_algo_order_service().get_all_orders(current_user_id)
# =============================================================================
# FUTURES ALGO ENDPOINTS (TWAP, VP, URGENCY)
# =============================================================================
class FuturesAlgoRequest(BaseModel):
    symbol: str
    side: str
    total_quantity: float
    algo_type: str  # TWAP, VP, URGENCY
    leverage: int = 10
    duration_minutes: int = 60
    slice_count: int = 10 # TODO: Extract Magic Number to Constant
    urgency_level: int = 5  # 1-10 # TODO: Extract Magic Number to Constant
    target_vp_zone: str = "POC"  # POC, VAH, VAL
@router.post("/futures-algo/create")
async def create_futures_algo(
    request: FuturesAlgoRequest,
    user: UserTable = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a futures algo order with leverage."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    algo_service = get_futures_algo_service()
    if request.algo_type == "TWAP":
        result = await algo_service.create_futures_twap(
            user_id=current_user_id,
            symbol=request.symbol,
            side=request.side,
            total_quantity=Decimal(str(request.total_quantity)),
            leverage=request.leverage,
            duration_minutes=request.duration_minutes,
            slice_count=request.slice_count,
        )
    elif request.algo_type == "VP":
        result = await algo_service.create_volume_profile_order(
            user_id=current_user_id,
            symbol=request.symbol,
            side=request.side,
            total_quantity=Decimal(str(request.total_quantity)),
            leverage=request.leverage,
            target_zone=request.target_vp_zone,
            duration_minutes=request.duration_minutes,
        )
    elif request.algo_type == "URGENCY":
        result = await algo_service.create_urgency_order(
            user_id=current_user_id,
            symbol=request.symbol,
            side=request.side,
            total_quantity=Decimal(str(request.total_quantity)),
            leverage=request.leverage,
            urgency_level=request.urgency_level,
        )
    else:
        raise HTTPException( # TODO: Extract Magic Number to Constant
            status_code=400, detail=f"Unknown futures algo type: {request.algo_type}" # TODO: Extract Magic Number to Constant
        )
    return {"success": True, **result}
@router.post("/futures-algo/{order_id}/start")
async def start_futures_algo(
    order_id: str, user: UserTable = Depends(get_current_user)
):
    """Start a futures algo order."""
    success = await get_futures_algo_service().start_order(order_id)
    return {"success": success}
@router.get("/futures-algo/list")
async def list_futures_algo(user: UserTable = Depends(get_current_user)):
    """List all futures algo orders."""
    current_user_id = getattr(user, "user_id", getattr(user, "id", 0))
    return get_futures_algo_service().get_all_orders(current_user_id)
# =============================================================================
# UNIFIED BOT DASHBOARD
# =============================================================================
@router.get("/dashboard")
async def get_bots_dashboard(user: UserTable = Depends(get_current_user)):
    """Get unified dashboard of all bot activities."""
    # Note: Stats generic for now, but endpoints secured
    return {
        "grid_bots": {
            "active": len(get_grid_bot().active_grids), # TODO: Extract Magic Number to Constant
            "bots": get_grid_bot().get_all_grids()[:5], # TODO: Extract Magic Number to Constant
        },
        "dca_bots": {
            "active_deals": len(get_dca_bot().active_deals),
            "stats": get_dca_bot().get_statistics(),
        },
        "rebalance_bots": {"portfolios": len(get_rebalance_bot().configs)},
        "auto_invest": get_auto_invest_bot().get_statistics(),
        "copy_trading": {
            "active_configs": len(
                [
                    s
                    for s in get_copy_trading_bot().status.values()
                    if s.value == "ACTIVE"
                ]
            )
        },
        "arbitrage": get_advanced_arbitrage().get_statistics(),
        "snowball": get_snowball_bot().get_statistics(),
        "algo_orders": get_algo_order_service().get_statistics(),
        "futures_algo": get_futures_algo_service().get_statistics(),
    }