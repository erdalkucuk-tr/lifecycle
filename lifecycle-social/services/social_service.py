import logging
import asyncio
from typing import List, Dict, Any
from datetime import datetime, timedelta

# Stub data
MOCK_PROFILES = {
    "user1": {"id": "user1", "username": "CryptoKing", "followers": 150, "pnl_30d": 25.5},
    "user2": {"id": "user2", "username": "SatoshiDisciple", "followers": 1200, "pnl_30d": 110.2},
    "user3": {"id": "user3", "username": "BearWhale", "followers": 5, "pnl_30d": -5.0},
}

MOCK_POSTS = [
    {"id": "p1", "user_id": "user2", "content": "Bitcoin looking bullish today! 🚀", "likes": 50, "timestamp": datetime.utcnow().isoformat()},
    {"id": "p2", "user_id": "user1", "content": "Just closed a great trade on ETH.", "likes": 12, "timestamp": (datetime.utcnow() - timedelta(hours=1)).isoformat()},
]

logger = logging.getLogger("social-service")

class SocialService:
    def __init__(self):
        pass

    async def get_profile(self, user_id: str) -> Dict[str, Any]:
        """Get user profile."""
        return MOCK_PROFILES.get(user_id, {})

    async def get_feed(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get global feed."""
        return MOCK_POSTS[:limit]

    async def get_leaderboard(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top traders based on PnL."""
        profiles = list(MOCK_PROFILES.values())
        # Sort by PnL desc
        profiles.sort(key=lambda x: x["pnl_30d"], reverse=True)
        return profiles[:limit]
    
    async def create_post(self, user_id: str, content: str) -> Dict[str, Any]:
        """Create a new social post."""
        new_post = {
            "id": f"p{len(MOCK_POSTS) + 1}",
            "user_id": user_id,
            "content": content,
            "likes": 0,
            "timestamp": datetime.utcnow().isoformat()
        }
        MOCK_POSTS.insert(0, new_post)
        logger.info(f"New post by {user_id}: {content}")
        return new_post

# Singleton
_social_service = None

def get_social_service():
    global _social_service
    if _social_service is None:
        _social_service = SocialService()
    return _social_service
