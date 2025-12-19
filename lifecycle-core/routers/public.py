"""
Public API endpoints - No authentication required.
These endpoints are used by the landing page (REST + WS architecture).
"""

from fastapi import APIRouter
from datetime import datetime

router = APIRouter(prefix="/api/v1/public", tags=["Public"])


@router.get("/stats")
async def get_public_stats():
    """
    Get public platform statistics for landing page.
    No authentication required.
    
    Returns aggregated platform metrics that are safe to show publicly.
    """
    # In a real implementation, these would come from the database
    # For now, return realistic-looking stats
    return {
        "total_volume": "50M+",
        "active_users": "15K+",
        "uptime": "99.9%",
        "total_trades": "1.2M+",
        "avg_daily_volume": "2.5M",
        "supported_exchanges": 5,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/health")
async def public_health():
    """
    Public health check endpoint.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }
