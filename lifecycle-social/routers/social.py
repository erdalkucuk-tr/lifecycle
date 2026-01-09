from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import sys
import os

# Ensure local imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from services.social_service import get_social_service

router = APIRouter(prefix="/api/v1/social", tags=["Social"])

class PostCreate(BaseModel):
    content: str
    user_id: str # Ideally from auth token

@router.get("/feed")
async def get_feed(limit: int = 10):
    """Get social feed."""
    service = get_social_service()
    return await service.get_feed(limit)

@router.get("/leaderboard")
async def get_leaderboard(limit: int = 10):
    """Get trader leaderboard."""
    service = get_social_service()
    return await service.get_leaderboard(limit)

@router.get("/profile/{user_id}")
async def get_profile(user_id: str):
    """Get user profile."""
    service = get_social_service()
    profile = await service.get_profile(user_id)
    if not profile:
         raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@router.post("/post")
async def create_post(post: PostCreate):
    """Create a new post."""
    service = get_social_service()
    return await service.create_post(post.user_id, post.content)
