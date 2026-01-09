from typing import Optional, List
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Depends
import sys
import os

# Ensure local imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from services.defi_service import get_defi_service, DeFiQuote

router = APIRouter(prefix="/api/v1/defi", tags=["DeFi"])

class SwapRequest(BaseModel):
    chain: str
    token_in: str
    token_out: str
    amount: float
    wallet_address: Optional[str] = None

@router.post("/quote", response_model=DeFiQuote)
async def get_swap_quote(request: SwapRequest):
    """
    Get the best swap rate from DeFi aggregators.
    """
    service = get_defi_service()
    quote = await service.get_best_quote(
        request.chain, request.token_in, request.token_out, request.amount
    )
    return quote

@router.post("/swap")
async def execute_defi_swap(request: SwapRequest):
    """
    Execute a real on-chain swap.
    """
    service = get_defi_service()
    # Get Quote
    quote = await service.get_best_quote(
        request.chain, request.token_in, request.token_out, request.amount
    )
    
    # Execute
    # In prod, we would decrypt the user's private key from a secure vault
    # result = await service.execute_swap(quote, private_key="encrypted_key_placeholder")
    
    # Returning 501 as on-chain execution requires live wallet integration
    raise HTTPException(
        status_code=501,
        detail="On-chain swap execution requires active Web3 provider configuration.",
    )

@router.get("/yields")
async def get_yields():
    """
    Get current high-yield farming opportunities.
    """
    service = get_defi_service()
    return await service.get_yield_farming_opportunities()

@router.get("/health")
async def health_check():
    return {"status": "operational", "service": "lifecycle-defi"}
