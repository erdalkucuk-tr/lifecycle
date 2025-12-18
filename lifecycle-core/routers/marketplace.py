from fastapi import APIRouter, Depends, HTTPException, Body
from typing import List
from services.marketplace_service import marketplace_service, StrategyItem
from routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/marketplace", tags=["marketplace"])

@router.get("", response_model=List[StrategyItem])
def list_strategies():
    """List all available strategies"""
    return marketplace_service.get_marketplace_items()

@router.post("/publish", response_model=StrategyItem)
def publish_strategy(
    name: str = Body(..., embed=True),
    description: str = Body(..., embed=True),
    price: float = Body(..., embed=True),
    code_content: str = Body(..., embed=True),
    user: dict = Depends(get_current_user)
):
    """Publish a new algorithm script"""
    try:
        return marketplace_service.publish_strategy(
            author_id=user['user_id'], 
            name=name, 
            description=description, 
            price=price, 
            code=code_content
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{strategy_id}/purchase")
def purchase(strategy_id: str, user: dict = Depends(get_current_user)):
    """Buy or download a strategy"""
    success = marketplace_service.purchase_strategy(user['user_id'], strategy_id)
    if not success:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return {"success": True, "message": "Strategy purchased successfully"}
