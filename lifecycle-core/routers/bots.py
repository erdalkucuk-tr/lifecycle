"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    UNIFIED BOT ROUTER                                        ║
║         API Endpoints for All Trading Bot Types                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Optional
from decimal import Decimal
from pydantic import BaseModel

# Import all bot services
from services.grid_bot import get_grid_bot, GridConfig, GridMode, GridDirection
from services.dca_bot import get_dca_bot, DCAConfig, DCAStrategy, DCAInterval
from services.rebalance_bot import get_rebalance_bot, RebalanceConfig, RebalanceMode, AssetAllocation
from services.auto_invest_bot import get_auto_invest_bot, InvestPlan, InvestInterval, InvestStrategy
from services.copy_trading_bot import get_copy_trading_bot, CopyConfig, CopyMode
from services.copy_trading_bot import get_copy_trading_bot, CopyConfig, CopyMode
from services.advanced_arbitrage import get_advanced_arbitrage, ArbitrageType
from services.ai_brain import ai_brain
from routers.auth import get_current_user
from models import TokenData
from fastapi import Depends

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
    mode: str = "ARITHMETIC"  # ARITHMETIC or GEOMETRIC
    direction: str = "NEUTRAL"  # NEUTRAL, LONG, SHORT
    leverage: int = 1
    trailing_enabled: bool = False
    ai_guardrail: bool = True # NEW: AI Brain Check

@router.post("/grid/create")
async def create_grid_bot(
    request: GridCreateRequest, 
    user: TokenData = Depends(get_current_user)
):
    """
    Create a new Grid Trading Bot.
    Includes AI Pre-Trade Analysis if enabled.
    """
    
    # 1. AI Analysis
    analysis = await ai_brain.analyze_trade(
        symbol=request.symbol, 
        user_config=request.dict(),
        skip_ai=not request.ai_guardrail
    )
    
    # 2. Log Decision (disabled - no DB session)
    # await ai_brain.log_decision(db, user.id, "GRID", analysis)
    
    if not analysis.approved:
        return {
            "success": False,
            "message": "AI Brain Rejected Trade",
            "reason": analysis.reason,
            "analysis": analysis.analysis
        }

    # 3. Proceed if Approved
    bot = get_grid_bot()
    config = GridConfig(
        id="",
        symbol=request.symbol,
        upper_price=Decimal(str(request.upper_price)),
        lower_price=Decimal(str(request.lower_price)),
        grid_count=request.grid_count,
        total_investment=Decimal(str(request.total_investment)),
        mode=GridMode(request.mode),
        direction=GridDirection(request.direction),
        leverage=request.leverage,
        trailing_enabled=request.trailing_enabled
    )
    bot_result = await bot.create_grid(config)
    
    # Merge AI analysis into result for frontend display
    if isinstance(bot_result, dict):
        bot_result["ai_analysis"] = analysis.dict()
        
    return bot_result

@router.get("/grid/list")
async def list_grid_bots():
    """List all active Grid bots."""
    return get_grid_bot().get_all_grids()

@router.get("/grid/{grid_id}")
async def get_grid_status(grid_id: str):
    """Get status of a specific Grid bot."""
    return get_grid_bot().get_grid_status(grid_id)

@router.post("/grid/{grid_id}/stop")
async def stop_grid_bot(grid_id: str):
    """Stop a Grid bot."""
    success = get_grid_bot().stop_grid(grid_id)
    return {"success": success}

# =============================================================================
# DCA BOT ENDPOINTS
# =============================================================================

class DCACreateRequest(BaseModel):
    symbol: str
    base_order_size: float
    safety_order_size: float
    safety_order_count: int = 5
    safety_order_step_pct: float = 2.0
    take_profit_pct: float = 3.0
    strategy: str = "STANDARD"  # STANDARD, MARTINGALE, ANTI_MARTINGALE, SMART_DCA

@router.post("/dca/create")
async def create_dca_bot(request: DCACreateRequest):
    """Create a new DCA Bot configuration."""
    bot = get_dca_bot()
    config = DCAConfig(
        id="",
        symbol=request.symbol,
        base_order_size=Decimal(str(request.base_order_size)),
        safety_order_size=Decimal(str(request.safety_order_size)),
        safety_order_count=request.safety_order_count,
        safety_order_step_pct=Decimal(str(request.safety_order_step_pct)),
        take_profit_pct=Decimal(str(request.take_profit_pct)),
        strategy=DCAStrategy(request.strategy)
    )
    return await bot.create_dca(config)

@router.post("/dca/{config_id}/start")
async def start_dca_deal(config_id: str, current_price: float):
    """Start a new DCA deal."""
    bot = get_dca_bot()
    deal = await bot.start_deal(config_id, Decimal(str(current_price)))
    return bot.get_deal_status(deal.id)

@router.get("/dca/deals")
async def list_dca_deals():
    """List all active DCA deals."""
    return get_dca_bot().get_all_deals()

@router.get("/dca/stats")
async def get_dca_statistics():
    """Get DCA bot statistics."""
    return get_dca_bot().get_statistics()

# =============================================================================
# REBALANCE BOT ENDPOINTS
# =============================================================================

class RebalanceCreateRequest(BaseModel):
    name: str
    allocations: List[dict]  # [{"symbol": "BTC", "target_pct": 50}, ...]
    mode: str = "THRESHOLD_BASED"
    threshold_pct: float = 5.0

@router.post("/rebalance/create")
async def create_rebalance_portfolio(request: RebalanceCreateRequest):
    """Create a new Rebalancing portfolio."""
    bot = get_rebalance_bot()
    allocations = [
        AssetAllocation(
            symbol=a["symbol"],
            target_pct=Decimal(str(a["target_pct"]))
        )
        for a in request.allocations
    ]
    config = RebalanceConfig(
        id="",
        name=request.name,
        allocations=allocations,
        mode=RebalanceMode(request.mode),
        threshold_pct=Decimal(str(request.threshold_pct))
    )
    return await bot.create_portfolio(config)

@router.get("/rebalance/{config_id}")
async def get_rebalance_status(config_id: str):
    """Get portfolio rebalancing status."""
    return get_rebalance_bot().get_portfolio_status(config_id)

@router.get("/rebalance/{config_id}/history")
async def get_rebalance_history(config_id: str, limit: int = 10):
    """Get rebalancing history."""
    return get_rebalance_bot().get_rebalance_history(config_id, limit)

# =============================================================================
# AUTO-INVEST ENDPOINTS
# =============================================================================

class AutoInvestCreateRequest(BaseModel):
    name: str
    symbol: str
    amount_per_interval: float
    interval: str = "DAILY"  # HOURLY, DAILY, WEEKLY, MONTHLY
    strategy: str = "FIXED"  # FIXED, SMART_DIP, LIMIT_ORDER
    total_budget: Optional[float] = None
    stake_after_buy: bool = False

@router.post("/auto-invest/create")
async def create_auto_invest_plan(request: AutoInvestCreateRequest):
    """Create a new Auto-Invest plan."""
    bot = get_auto_invest_bot()
    plan = InvestPlan(
        id="",
        name=request.name,
        symbol=request.symbol,
        amount_per_interval=Decimal(str(request.amount_per_interval)),
        interval=InvestInterval(request.interval),
        strategy=InvestStrategy(request.strategy),
        total_budget=Decimal(str(request.total_budget)) if request.total_budget else None,
        stake_after_buy=request.stake_after_buy
    )
    return await bot.create_plan(plan)

@router.get("/auto-invest/list")
async def list_auto_invest_plans():
    """List all Auto-Invest plans."""
    return get_auto_invest_bot().get_all_plans()

@router.post("/auto-invest/{plan_id}/pause")
async def pause_auto_invest(plan_id: str):
    """Pause an Auto-Invest plan."""
    return {"success": get_auto_invest_bot().pause_plan(plan_id)}

@router.post("/auto-invest/{plan_id}/resume")
async def resume_auto_invest(plan_id: str):
    """Resume an Auto-Invest plan."""
    return {"success": get_auto_invest_bot().resume_plan(plan_id)}

@router.get("/auto-invest/stats")
async def get_auto_invest_stats():
    """Get Auto-Invest statistics."""
    return get_auto_invest_bot().get_statistics()

# =============================================================================
# COPY TRADING ENDPOINTS
# =============================================================================

class CopyTradingRequest(BaseModel):
    leader_id: int
    allocated_amount: float
    copy_mode: str = "MIRROR_ALL"
    size_multiplier: float = 1.0
    max_daily_trades: int = 20

@router.post("/copy-trading/start")
async def start_copy_trading(request: CopyTradingRequest):
    """Start copying a leader."""
    bot = get_copy_trading_bot()
    config = CopyConfig(
        id="",
        follower_id=1,  # Would come from auth
        leader_id=request.leader_id,
        allocated_amount=Decimal(str(request.allocated_amount)),
        copy_mode=CopyMode(request.copy_mode),
        size_multiplier=Decimal(str(request.size_multiplier)),
        max_daily_trades=request.max_daily_trades
    )
    return await bot.start_copying(config)

@router.get("/copy-trading/{config_id}")
async def get_copy_status(config_id: str):
    """Get copy trading status."""
    return get_copy_trading_bot().get_copy_status(config_id)

@router.get("/copy-trading/leaders")
async def get_top_leaders(limit: int = 10):
    """Get top performing leaders."""
    return get_copy_trading_bot().get_top_leaders(limit)

@router.post("/copy-trading/{config_id}/stop")
async def stop_copy_trading(config_id: str):
    """Stop copying a leader."""
    return {"success": get_copy_trading_bot().stop_copying(config_id)}

# =============================================================================
# ADVANCED ARBITRAGE ENDPOINTS
# =============================================================================

@router.get("/arbitrage/opportunities")
async def get_arbitrage_opportunities(arb_type: Optional[str] = None):
    """Get current arbitrage opportunities."""
    engine = get_advanced_arbitrage()
    type_filter = ArbitrageType(arb_type) if arb_type else None
    return engine.get_opportunities(type_filter)

@router.post("/arbitrage/execute/{opportunity_id}")
async def execute_arbitrage(opportunity_id: str, amount: float = 1000):
    """Execute an arbitrage opportunity."""
    engine = get_advanced_arbitrage()
    return await engine.execute_opportunity(opportunity_id, Decimal(str(amount)))

@router.get("/arbitrage/stats")
async def get_arbitrage_stats():
    """Get arbitrage engine statistics."""
    return get_advanced_arbitrage().get_statistics()

# =============================================================================
# UNIFIED BOT DASHBOARD
# =============================================================================

@router.get("/dashboard")
async def get_bots_dashboard():
    """Get unified dashboard of all bot activities."""
    return {
        "grid_bots": {
            "active": len(get_grid_bot().active_grids),
            "bots": get_grid_bot().get_all_grids()[:5]
        },
        "dca_bots": {
            "active_deals": len(get_dca_bot().active_deals),
            "stats": get_dca_bot().get_statistics()
        },
        "rebalance_bots": {
            "portfolios": len(get_rebalance_bot().configs)
        },
        "auto_invest": get_auto_invest_bot().get_statistics(),
        "copy_trading": {
            "active_configs": len([s for s in get_copy_trading_bot().status.values() if s.value == "ACTIVE"])
        },
        "arbitrage": get_advanced_arbitrage().get_statistics()
    }
