
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import List, Dict, Optional
from services.advanced_arbitrage import get_advanced_arbitrage, ArbitrageType
from routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/arbitrage", tags=["Arbitrage"])

@router.get("/opportunities")
async def get_opportunities(type: Optional[str] = None):
    """Get active arbitrage opportunities from the Advanced Engine."""
    engine = get_advanced_arbitrage()
    arb_type = ArbitrageType(type) if type else None
    return engine.get_opportunities(arb_type)

@router.get("/stats")
async def get_stats():
    """Get advanced arbitrage engine statistics."""
    engine = get_advanced_arbitrage()
    return engine.get_statistics()

@router.post("/scan")
async def trigger_scan(background_tasks: BackgroundTasks, user=Depends(get_current_user)):
    """Trigger a manual scan (Simulated mostly, as Scheduler handles real time)."""
    # Just a placeholder acknowledgement
    return {"message": "Arbitrage scan is managed by the autonomous scheduler."}

@router.get("/config")
async def get_config():
    """Get arbitrage configuration."""
    engine = get_advanced_arbitrage()
    return {
        "strategies": [t.value for t in ArbitrageType],
        "fees": {k: float(v) for k,v in engine.fees.items()},
        "min_profit_pct": {k.value: float(v) for k,v in engine.min_profit_pct.items()}
    }
