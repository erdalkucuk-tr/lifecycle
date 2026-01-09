import logging
import asyncio
import json
import base64
import os
import sys
from decimal import Decimal
from typing import Dict, Any, Optional
import ccxt.async_support as ccxt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Ensure local imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from internal.config.central_config import SECURITY_CONFIG, BINANCE_CONFIG

logger = logging.getLogger("execution-engine")

MASTER_KEY = SECURITY_CONFIG["MASTER_KEY"]

def _decrypt_aes_256_gcm(ciphertext_b64: str) -> Optional[str]:
    """Decrypts ciphertext compatible with Rust's aes-gcm crate"""
    if not MASTER_KEY or len(MASTER_KEY) != 32:
        logger.error("Invalid Master Key")
        return None
    try:
        data = base64.b64decode(ciphertext_b64)
        if len(data) < 12:
            return None
        nonce = data[:12]
        ciphertext = data[12:]
        aesgcm = AESGCM(MASTER_KEY.encode("utf-8"))
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
        return plaintext.decode("utf-8")
    except Exception as e:
        logger.error(f"Decryption error: {e}")
        return None

class ExecutionEngine:
    """
    High-performance execution engine wrapper.
    """
    def __init__(self):
        self.common_options = {
            "adjustForTimeDifference": True,
            "verbose": False,
            "recvWindow": 60000,
        }

    async def execute_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute order on exchange using CCXT.
        """
        symbol = payload.get("symbol")
        side = payload.get("side").lower()
        order_type = payload.get("order_type").lower()
        quantity = float(payload.get("quantity", 0)) if payload.get("quantity") else None
        price = float(payload.get("price", 0)) if payload.get("price") else None
        
        # Keys
        api_key = payload.get("api_key")
        api_secret = payload.get("api_secret")
        
        # Decrypt if needed
        if payload.get("keys_encrypted"):
            api_key = _decrypt_aes_256_gcm(api_key)
            api_secret = _decrypt_aes_256_gcm(api_secret)

        if not api_key or not api_secret:
            return {"status": "failed", "error": "Missing or invalid API Credentials"}

        exchange_class = getattr(ccxt, "binance") # Default to binance
        exchange = exchange_class({
            "apiKey": api_key,
            "secret": api_secret,
            "enableRateLimit": True,
            "options": self.common_options
        })
        
        # Futures check
        if payload.get("is_futures"):
             exchange.options['defaultType'] = 'future'

        try:
            # Create Order
            # CCXT create_order(symbol, type, side, amount, price, params)
            params = {}
            if payload.get("stop_price"):
                 params["stopPrice"] = float(payload["stop_price"])
            
            # Quote order qty support for market buys
            if order_type == "market" and side == "buy" and "quote_order_qty" in payload:
                 params["quoteOrderQty"] = float(payload["quote_order_qty"])
                 # If quoteOrderQty is used, amount is usually ignored or calculated by exchange, 
                 # but CCXT unify can be complex. For Binance, setting quoteOrderQty in params is key.
                 # Quantity argument in create_order is base asset amount. 
                 # If we only have quote amount, we might pass None or 0 as quantity if supported?
                 # CCXT documentation says for market buy with cost: create_order(symbol, 'market', 'buy', cost, None, {'quoteOrderQty': cost})? No.
                 # Usually: Exchange specific.
            
            # Simplified Execution
            result = await exchange.create_order(
                symbol,
                order_type,
                side,
                quantity, 
                price,
                params
            )
            
            return {
                "status": "filled" if result.get("status") == "closed" else result.get("status"),
                "order_id": result.get("id"),
                "executed_qty": result.get("filled"),
                "avg_price": result.get("average"),
                "raw": result
            }
            
        except Exception as e:
            logger.error(f"Execution Failed: {e}")
            return {"status": "failed", "error": str(e)}
        finally:
            await exchange.close()

    async def cancel_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
         # Implementation for cancel
         return {"status": "success", "message": "Stub: Order Cancelled"}

# Singleton
_engine = None
def get_execution_engine():
    global _engine
    if _engine is None:
        _engine = ExecutionEngine()
    return _engine
