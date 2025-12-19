from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from services.vertex_ai import chat_with_assistant
import logging

from routers.auth import get_current_user
from services.paper_trading import get_paper_engine

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])
logger = logging.getLogger("ai_router")

@router.post("/message")
@router.post("/message")
async def chat_message(message: str, user: dict = Depends(get_current_user)):
    """
    Chat endpoint for the AI Assistant.
    """
    chat_endpoint_logger = logging.getLogger("ai_router")
    try:
        if not message:
            raise HTTPException(status_code=400, detail="Message cannot be empty")

        # Fetch Real Context
        engine = get_paper_engine(user['user_id'])
        port_stats = engine.get_portfolio() # balance, equity, open_positions
        
        context = {
            "user_id": user['user_id'],
            "balance": port_stats.get('balance'),
            "equity": port_stats.get('equity'),
            "unrealized_pnl": port_stats.get('unrealized_pnl'),
            "open_positions_count": port_stats.get('open_positions'),
            "total_return_pct": port_stats.get('total_return_pct'),
            "system_status": "ONLINE",
            "market_mode": "LIVE (Simulated Execution)"
        }

        response = await chat_with_assistant(message, context)
        
        # Check for error responses from the service
        if response.startswith("ERROR:") or response == "AI_NOT_CONFIGURED":
             logger.error(f"AI Service Error: {response}")
             # Return a friendly fallback instead of 500 if AI is just unconfigured
             if response == "AI_NOT_CONFIGURED":
                 return {"response": "AI anahtarı yapılandırılmamış. Lütfen sistem yöneticisi ile iletişime geçin."}
             return {"response": "Üzgünüm, şu an bağlantıda bir sorun var."}

        return {"response": response}

    except Exception as e:
        logger.error(f"Chat Endpoint Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
