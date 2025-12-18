from fastapi import APIRouter, Depends, HTTPException
from typing import List
from models import SocialProfile, CopyTradeRelation
from services.social_service import social_service
from routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/social", tags=["social"])

@router.get("/leaderboard")
def get_leaderboard(limit: int = 10):
    """Get top performing traders"""
    return social_service.get_leaderboard(limit)

@router.get("/profile/{slug}")
def get_profile(slug: str):
    """Get public profile by slug"""
    profile = social_service.get_profile(slug)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@router.post("/follow")
def follow_trader(leader_id: int, amount: float, user: dict = Depends(get_current_user)):
    """Start copying a trader"""
    try:
        return social_service.follow_trader(user['user_id'], leader_id, amount)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/unfollow")
def unfollow_trader(leader_id: int, user: dict = Depends(get_current_user)):
    """Stop copying a trader"""
    success = social_service.unfollow_trader(user['user_id'], leader_id)
    if not success:
        return {"success": False, "message": "Not following this trader"}
    return {"success": True}

@router.get("/portfolio")
def get_copy_portfolio(user: dict = Depends(get_current_user)):
    """Get list of traders being copied by current user"""
    return social_service.get_my_copy_portfolio(user['user_id'])
