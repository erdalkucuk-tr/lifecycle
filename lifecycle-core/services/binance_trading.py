"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                        BINANCE LIVE TRADING SERVICE                          ║
║              Real Order Execution and Portfolio Management                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  This service handles:                                                       ║
║  - Binance API authentication                                                ║
║  - Real order placement (Market/Limit)                                       ║
║  - Balance and position synchronization                                      ║
║  - Order status tracking                                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import hmac
import hashlib
import time
import httpx
import aiohttp
import logging
from typing import Optional, Dict, Literal, List
from decimal import Decimal
from dataclasses import dataclass
from services.rate_limiter import get_binance_limiter
from services.crypto import CryptoService

logger = logging.getLogger("binance_trading")


# =============================================================================
# DATA CLASSES
# =============================================================================
@dataclass
class BinanceOrder:
    symbol: str
    order_id: int
    client_order_id: str
    side: Literal["BUY", "SELL"]
    order_type: Literal["MARKET", "LIMIT", "STOP_LOSS_LIMIT", "TAKE_PROFIT_LIMIT"]
    status: str
    quantity: Decimal
    price: Optional[Decimal]
    executed_qty: Decimal
    avg_price: Decimal
    time: int


@dataclass
class BinancePosition:
    symbol: str
    quantity: Decimal
    avg_entry_price: Decimal
    current_price: Decimal
    unrealized_pnl: Decimal
    unrealized_pnl_pct: Decimal
    leverage: int = 1


# =============================================================================
# BINANCE TRADING SERVICE
# =============================================================================
class BinanceTradingService:
    """
    Service for executing real trades on Binance.
    Handles authentication, order placement, and balance management.
    """
    
    BASE_URL = "https://api.binance.com"
    
    def __init__(self, api_key: str, api_secret: str, user_id_for_limiter: str = "global"):
        """
        Initialize with decrypted API credentials.
        
        Args:
            api_key: Binance API key
            api_secret: Binance API secret
        """
        self.api_key = api_key
        self.api_secret = api_secret
        # Use API key as unique ID for limiting if user_id not provided, or provided ID
        # Actually API Key is the limit scope for Binance.
        # But we might want to group by user.
        # Let's use api_key[-8:] as a short identifier or valid key.
        self.limiter_id = api_key if api_key else "public"
        
        self.limiter = get_binance_limiter(self.limiter_id)
        self._symbol_info: Dict[str, dict] = {}
    
    # =========================================================================
    # AUTHENTICATION
    # =========================================================================
    def _generate_signature(self, params: dict) -> str:
        """Generate HMAC SHA256 signature for request."""
        query_string = "&".join([f"{k}={v}" for k, v in sorted(params.items())])
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def _get_headers(self) -> dict:
        """Get request headers with API key."""
        return {
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded"
        }
    
    async def _signed_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        weight: int = 1
    ) -> dict:
        """Make a signed request to Binance API with Rate Limiting."""
        
        # 1. Determine Weight (if default)
        # Some endpoints are heavy
        if weight == 1:
            if "account" in endpoint: weight = 10
            elif "myTrades" in endpoint: weight = 10
            elif "allOrders" in endpoint: weight = 10
            elif "openOrders" in endpoint: weight = 3
        
        # 2. Check Rate Limits
        # General Request Weight
        await self.limiter.check_request(weight)
        
        # Specific Order Limits for POST orders
        if method == "POST" and "order" in endpoint:
             await self.limiter.check_order()

        params = params or {}
        params["timestamp"] = int(time.time() * 1000)
        params["signature"] = self._generate_signature(params)
        
        url = f"{self.BASE_URL}{endpoint}"
        
        async with aiohttp.ClientSession() as session:
            if method == "GET":
                async with session.get(url, params=params, headers=self._get_headers()) as resp:
                    data = await resp.json()
                    if resp.status != 200:
                        logger.error(f"Binance API Error: {data}")
                        raise Exception(f"Binance API Error: {data.get('msg', 'Unknown error')}")
                    return data
            elif method == "POST":
                async with session.post(url, data=params, headers=self._get_headers()) as resp:
                    data = await resp.json()
                    if resp.status != 200:
                        logger.error(f"Binance API Error: {data}")
                        raise Exception(f"Binance API Error: {data.get('msg', 'Unknown error')}")
                    return data
            elif method == "DELETE":
                async with session.delete(url, params=params, headers=self._get_headers()) as resp:
                    data = await resp.json()
                    if resp.status != 200:
                        logger.error(f"Binance API Error: {data}")
                        raise Exception(f"Binance API Error: {data.get('msg', 'Unknown error')}")
                    return data
    
    # =========================================================================
    # ACCOUNT INFO
    # =========================================================================
    async def get_account_info(self) -> dict:
        """Get account information including balances."""
        return await self._signed_request("GET", "/api/v3/account")
    
    async def get_balance(self, asset: str = "USDT") -> Decimal:
        """Get available balance for a specific asset."""
        account = await self.get_account_info()
        for balance in account.get("balances", []):
            if balance["asset"] == asset:
                return Decimal(balance["free"])
        return Decimal("0")
    
    async def get_all_balances(self) -> Dict[str, Decimal]:
        """Get all non-zero balances."""
        account = await self.get_account_info()
        balances = {}
        for balance in account.get("balances", []):
            free = Decimal(balance["free"])
            locked = Decimal(balance["locked"])
            total = free + locked
            if total > 0:
                balances[balance["asset"]] = {
                    "free": free,
                    "locked": locked,
                    "total": total
                }
        return balances
    
    # =========================================================================
    # SYMBOL INFO (for precision)
    # =========================================================================
    async def get_symbol_info(self, symbol: str) -> dict:
        """Get trading rules for a symbol."""
        if symbol in self._symbol_info:
            return self._symbol_info[symbol]
        
        async with aiohttp.ClientSession() as session:
            url = f"{self.BASE_URL}/api/v3/exchangeInfo"
            async with session.get(url, params={"symbol": symbol}) as resp:
                data = await resp.json()
                for sym in data.get("symbols", []):
                    if sym["symbol"] == symbol:
                        self._symbol_info[symbol] = sym
                        return sym
        return {}
    
    def _get_precision(self, symbol_info: dict) -> tuple:
        """Extract precision from symbol info."""
        price_precision = 8
        qty_precision = 8
        min_qty = Decimal("0.00001")
        min_notional = Decimal("10")
        
        for f in symbol_info.get("filters", []):
            if f["filterType"] == "PRICE_FILTER":
                tick_size = Decimal(f["tickSize"])
                price_precision = abs(tick_size.as_tuple().exponent)
            elif f["filterType"] == "LOT_SIZE":
                step_size = Decimal(f["stepSize"])
                qty_precision = abs(step_size.as_tuple().exponent)
                min_qty = Decimal(f["minQty"])
            elif f["filterType"] == "NOTIONAL":
                min_notional = Decimal(f.get("minNotional", "10"))
        
        return price_precision, qty_precision, min_qty, min_notional
    
    def _round_quantity(self, quantity: Decimal, precision: int) -> Decimal:
        """Round quantity to required precision."""
        return quantity.quantize(Decimal(10) ** -precision, rounding=ROUND_DOWN)
    
    def _round_price(self, price: Decimal, precision: int) -> Decimal:
        """Round price to required precision."""
        return price.quantize(Decimal(10) ** -precision, rounding=ROUND_DOWN)
    
    # =========================================================================
    # MARKET DATA
    # =========================================================================
    async def get_24h_ticker(self, symbol: str) -> Optional[dict]:
        """
        Get 24hr ticker price change statistics.
        """
        try:
            return await self._signed_request("GET", "/api/v3/ticker/24hr", {"symbol": symbol}, weight=1)
        except Exception as e:
            logger.error(f"Failed to get 24h ticker for {symbol}: {e}")
            return None
    
    # =========================================================================
    # ORDER PLACEMENT
    # =========================================================================
    async def place_market_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: Decimal,
        quote_order_qty: Optional[Decimal] = None
    ) -> BinanceOrder:
        """
        Place a market order.
        
        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            side: "BUY" or "SELL"
            quantity: Amount of base asset (for SELL or BUY by quantity)
            quote_order_qty: Amount of quote asset to spend (for BUY by USDT amount)
        """
        symbol_info = await self.get_symbol_info(symbol)
        price_prec, qty_prec, min_qty, min_notional = self._get_precision(symbol_info)
        
        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET"
        }
        
        if quote_order_qty and side == "BUY":
            # Buy with specific USDT amount
            params["quoteOrderQty"] = str(self._round_price(quote_order_qty, 2))
        else:
            # Buy/Sell specific quantity
            rounded_qty = self._round_quantity(quantity, qty_prec)
            if rounded_qty < min_qty:
                raise ValueError(f"Quantity {rounded_qty} below minimum {min_qty}")
            params["quantity"] = str(rounded_qty)
        
        logger.info(f"📤 Placing MARKET {side} order: {symbol} qty={params.get('quantity', params.get('quoteOrderQty'))}")
        
        result = await self._signed_request("POST", "/api/v3/order", params)
        
        order = BinanceOrder(
            symbol=result["symbol"],
            order_id=result["orderId"],
            client_order_id=result["clientOrderId"],
            side=result["side"],
            order_type=result["type"],
            status=result["status"],
            quantity=Decimal(result["origQty"]),
            price=None,
            executed_qty=Decimal(result["executedQty"]),
            avg_price=Decimal(result["fills"][0]["price"]) if result.get("fills") else Decimal("0"),
            time=result["transactTime"]
        )
        
        logger.info(f"✅ Order filled: {order.symbol} {order.side} {order.executed_qty} @ {order.avg_price}")
        return order
    
    async def place_limit_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: Decimal,
        price: Decimal,
        time_in_force: str = "GTC"
    ) -> BinanceOrder:
        """
        Place a limit order.
        
        Args:
            symbol: Trading pair
            side: "BUY" or "SELL"
            quantity: Amount of base asset
            price: Limit price
            time_in_force: GTC, IOC, or FOK
        """
        symbol_info = await self.get_symbol_info(symbol)
        price_prec, qty_prec, min_qty, min_notional = self._get_precision(symbol_info)
        
        rounded_qty = self._round_quantity(quantity, qty_prec)
        rounded_price = self._round_price(price, price_prec)
        
        if rounded_qty < min_qty:
            raise ValueError(f"Quantity {rounded_qty} below minimum {min_qty}")
        
        notional = rounded_qty * rounded_price
        if notional < min_notional:
            raise ValueError(f"Order value {notional} below minimum {min_notional}")
        
        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "timeInForce": time_in_force,
            "quantity": str(rounded_qty),
            "price": str(rounded_price)
        }
        
        logger.info(f"📤 Placing LIMIT {side} order: {symbol} qty={rounded_qty} @ {rounded_price}")
        
        result = await self._signed_request("POST", "/api/v3/order", params)
        
        return BinanceOrder(
            symbol=result["symbol"],
            order_id=result["orderId"],
            client_order_id=result["clientOrderId"],
            side=result["side"],
            order_type=result["type"],
            status=result["status"],
            quantity=Decimal(result["origQty"]),
            price=Decimal(result["price"]),
            executed_qty=Decimal(result["executedQty"]),
            avg_price=Decimal(result.get("price", "0")),
            time=result["transactTime"]
        )
    
    async def place_stop_loss_order(
        self,
        symbol: str,
        quantity: Decimal,
        stop_price: Decimal,
        limit_price: Optional[Decimal] = None
    ) -> BinanceOrder:
        """Place a stop-loss order."""
        symbol_info = await self.get_symbol_info(symbol)
        price_prec, qty_prec, min_qty, _ = self._get_precision(symbol_info)
        
        rounded_qty = self._round_quantity(quantity, qty_prec)
        rounded_stop = self._round_price(stop_price, price_prec)
        
        if limit_price:
            rounded_limit = self._round_price(limit_price, price_prec)
            params = {
                "symbol": symbol,
                "side": "SELL",
                "type": "STOP_LOSS_LIMIT",
                "timeInForce": "GTC",
                "quantity": str(rounded_qty),
                "price": str(rounded_limit),
                "stopPrice": str(rounded_stop)
            }
        else:
            params = {
                "symbol": symbol,
                "side": "SELL",
                "type": "STOP_LOSS",
                "quantity": str(rounded_qty),
                "stopPrice": str(rounded_stop)
            }
        
        logger.info(f"📤 Placing STOP_LOSS order: {symbol} qty={rounded_qty} stop={rounded_stop}")
        
        result = await self._signed_request("POST", "/api/v3/order", params)
        
        return BinanceOrder(
            symbol=result["symbol"],
            order_id=result["orderId"],
            client_order_id=result["clientOrderId"],
            side=result["side"],
            order_type=result["type"],
            status=result["status"],
            quantity=Decimal(result["origQty"]),
            price=Decimal(result.get("price", "0")),
            executed_qty=Decimal(result["executedQty"]),
            avg_price=Decimal(result.get("price", "0")),
            time=result["transactTime"]
        )
    
    async def place_take_profit_order(
        self,
        symbol: str,
        quantity: Decimal,
        stop_price: Decimal,
        limit_price: Optional[Decimal] = None
    ) -> BinanceOrder:
        """Place a take-profit order."""
        symbol_info = await self.get_symbol_info(symbol)
        price_prec, qty_prec, _, _ = self._get_precision(symbol_info)
        
        rounded_qty = self._round_quantity(quantity, qty_prec)
        rounded_stop = self._round_price(stop_price, price_prec)
        
        if limit_price:
            rounded_limit = self._round_price(limit_price, price_prec)
            params = {
                "symbol": symbol,
                "side": "SELL",
                "type": "TAKE_PROFIT_LIMIT",
                "timeInForce": "GTC",
                "quantity": str(rounded_qty),
                "price": str(rounded_limit),
                "stopPrice": str(rounded_stop)
            }
        else:
            params = {
                "symbol": symbol,
                "side": "SELL",
                "type": "TAKE_PROFIT",
                "quantity": str(rounded_qty),
                "stopPrice": str(rounded_stop)
            }
        
        logger.info(f"📤 Placing TAKE_PROFIT order: {symbol} qty={rounded_qty} stop={rounded_stop}")
        
        result = await self._signed_request("POST", "/api/v3/order", params)
        
        return BinanceOrder(
            symbol=result["symbol"],
            order_id=result["orderId"],
            client_order_id=result["clientOrderId"],
            side=result["side"],
            order_type=result["type"],
            status=result["status"],
            quantity=Decimal(result["origQty"]),
            price=Decimal(result.get("price", "0")),
            executed_qty=Decimal(result["executedQty"]),
            avg_price=Decimal(result.get("price", "0")),
            time=result["transactTime"]
        )
    
    
    async def place_oco_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: Decimal,
        price: Decimal,          # Take Profit Price (Limit Maker)
        stop_price: Decimal,     # Stop Loss Trigger
        stop_limit_price: Optional[Decimal] = None # Stop Loss Limit (Limit)
    ) -> dict:
        """
        Place an OCO (One-Cancels-the-Other) order.
        Essential for setting SL and TP simultaneously.
        """
        symbol_info = await self.get_symbol_info(symbol)
        price_prec, qty_prec, min_qty, _ = self._get_precision(symbol_info)
        
        rounded_qty = self._round_quantity(quantity, qty_prec)
        rounded_price = self._round_price(price, price_prec)
        rounded_stop = self._round_price(stop_price, price_prec)
        rounded_stop_limit = self._round_price(stop_limit_price or stop_price, price_prec)
        
        if rounded_qty < min_qty:
            raise ValueError(f"Quantity {rounded_qty} below minimum {min_qty}")
            
        params = {
            "symbol": symbol,
            "side": side,
            "quantity": str(rounded_qty),
            "price": str(rounded_price),               # Leg 1: Take Profit
            "stopPrice": str(rounded_stop),            # Leg 2: Stop Trigger
            "stopLimitPrice": str(rounded_stop_limit), # Leg 2: Stop Limit
            "stopLimitTimeInForce": "GTC"
        }
        
        logger.info(f"🛡️ Placing OCO for {symbol}: TP={rounded_price}, SL={rounded_stop}")
        
        return await self._signed_request("POST", "/api/v3/order/oco", params)

    # =========================================================================
    # ORDER MANAGEMENT
    # =========================================================================
    async def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        params = {
            "symbol": symbol,
            "orderId": order_id
        }
        logger.info(f"❌ Cancelling order: {symbol} #{order_id}")
        return await self._signed_request("DELETE", "/api/v3/order", params)
    
    async def get_order_status(self, symbol: str, order_id: int) -> dict:
        """Get status of a specific order."""
        params = {
            "symbol": symbol,
            "orderId": order_id
        }
        return await self._signed_request("GET", "/api/v3/order", params)
    
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[dict]:
        """Get all open orders."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return await self._signed_request("GET", "/api/v3/openOrders", params)
    
    async def get_all_orders(self, symbol: str, limit: int = 100) -> List[dict]:
        """Get order history for a symbol."""
        params = {
            "symbol": symbol,
            "limit": limit
        }
        return await self._signed_request("GET", "/api/v3/allOrders", params)
    
    # =========================================================================
    # POSITION TRACKING
    # =========================================================================
    async def get_positions(self) -> List[BinancePosition]:
        """
        Get all current positions (assets with balances).
        Calculates unrealized P&L for each position.
        """
        balances = await self.get_all_balances()
        positions = []
        
        for asset, balance_info in balances.items():
            if asset == "USDT" or balance_info["total"] == 0:
                continue
            
            symbol = f"{asset}USDT"
            try:
                # Get current price
                async with aiohttp.ClientSession() as session:
                    url = f"{self.BASE_URL}/api/v3/ticker/price"
                    async with session.get(url, params={"symbol": symbol}) as resp:
                        if resp.status != 200:
                            continue
                        data = await resp.json()
                        current_price = Decimal(data["price"])
                
                # Get average entry price from recent trades
                trades = await self._signed_request("GET", "/api/v3/myTrades", {
                    "symbol": symbol,
                    "limit": 100
                })
                
                if not trades:
                    avg_entry = current_price
                else:
                    # Calculate weighted average entry price
                    total_qty = Decimal("0")
                    total_cost = Decimal("0")
                    for trade in trades:
                        if trade["isBuyer"]:
                            qty = Decimal(trade["qty"])
                            price = Decimal(trade["price"])
                            total_qty += qty
                            total_cost += qty * price
                    
                    avg_entry = total_cost / total_qty if total_qty > 0 else current_price
                
                # Calculate P&L
                qty = balance_info["total"]
                unrealized_pnl = (current_price - avg_entry) * qty
                unrealized_pnl_pct = ((current_price / avg_entry) - 1) * 100 if avg_entry > 0 else Decimal("0")
                
                positions.append(BinancePosition(
                    symbol=symbol,
                    quantity=qty,
                    avg_entry_price=avg_entry,
                    current_price=current_price,
                    unrealized_pnl=unrealized_pnl,
                    unrealized_pnl_pct=unrealized_pnl_pct
                ))
                
            except Exception as e:
                logger.debug(f"Could not get position for {asset}: {e}")
                continue
        
        return positions
    
    # =========================================================================
    # UTILITY
    # =========================================================================
    async def test_connection(self) -> bool:
        """Test API connection and permissions."""
        try:
            account = await self.get_account_info()
            permissions = account.get("permissions", [])
            logger.info(f"✅ Binance connection successful. Permissions: {permissions}")
            return True
        except Exception as e:
            logger.error(f"❌ Binance connection failed: {e}")
            return False



# =============================================================================
# BINANCE FUTURES SERVICE
# =============================================================================
class BinanceFuturesService(BinanceTradingService):
    """
    Service for executing Futures trades (Long/Short) on Binance.
    """
    BASE_URL = "https://fapi.binance.com"

    async def get_account_info(self) -> dict:
        """Get futures account information."""
        return await self._signed_request("GET", "/fapi/v2/account")

    async def get_position_risk(self, symbol: Optional[str] = None) -> List[dict]:
        """Get position information (Lev, PnL, etc)."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return await self._signed_request("GET", "/fapi/v2/positionRisk", params)

    async def change_leverage(self, symbol: str, leverage: int) -> dict:
        """Change leverage for a symbol."""
        params = {
            "symbol": symbol,
            "leverage": leverage
        }
        return await self._signed_request("POST", "/fapi/v1/leverage", params)
    
    async def place_futures_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        position_side: Literal["LONG", "SHORT"],
        quantity: Decimal,
        order_type: str = "MARKET",
        price: Optional[Decimal] = None
    ) -> BinanceOrder:
        """
        Place a Futures Order.
        Args:
            symbol: BTCUSDT
            side: BUY (Open Long / Close Short) or SELL (Open Short / Close Long)
            position_side: LONG or SHORT (Hedge Mode) or BOTH (One-way)
            quantity: Amount
        """
        # For simplicity, assuming One-Way Mode (positionSide not needed or defaults)
        # But if Hedge Mode is on, positionSide is mandatory.
        # We'll include positionSide parameter but default to 'BOTH' for One-Way compliance if needed.
        # Actually, if user is in Hedge Mode, they MUST specify LONG or SHORT.
        
        # We'll check precision first (reusing logic if possible or fetching from fapi)
        # Note: _get_precision uses Spot endpoint in parent. We should override or accept it logic for now.
        # Ideally we fetch symbol info from fapi.
        
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity)
        }
        
        # If in Hedge Mode, positionSide is required. 
        # For now, let's assume One-Way mode ("BOTH") or generic.
        # If the user wants to Short in One-Way mode:
        # Open Short = SELL
        # Close Short = BUY
        # Open Long = BUY
        # Close Long = SELL
        
        if price:
            params["price"] = str(price)
            params["timeInForce"] = "GTC"
            
        logger.info(f"🚀 [FUTURES] Placing {side} Order: {symbol} Qty={quantity}")
        result = await self._signed_request("POST", "/fapi/v1/order", params)
        
        return BinanceOrder(
            symbol=result["symbol"],
            order_id=result["orderId"],
            client_order_id=result["clientOrderId"],
            side=result["side"],
            order_type=result["type"],
            status=result["status"],
            quantity=Decimal(result["origQty"]),
            price=Decimal(result.get("price", "0")),
            executed_qty=Decimal(result["executedQty"]),
            time=result["updateTime"]
        )

    async def get_positions(self) -> List[BinancePosition]:
        """
        Get all current open positions for Futures.
        Uses /fapi/v2/positionRisk.
        """
        try:
            risk_data = await self.get_position_risk()
            positions = []
            
            for p in risk_data:
                amt = Decimal(p["positionAmt"])
                if amt == 0:
                    continue
                    
                entry_price = Decimal(p["entryPrice"])
                mark_price = Decimal(p["markPrice"])
                leverage = int(p.get("leverage", 1))
                unrealized_pnl = Decimal(p["unRealizedProfit"])
                
                # Calculate ROE %
                roe_pct = Decimal("0")
                if entry_price > 0:
                    direction = 1 if amt > 0 else -1
                    price_diff = (mark_price - entry_price) * direction
                    roe_pct = (price_diff / entry_price) * leverage * 100
                
                positions.append(BinancePosition(
                    symbol=p["symbol"],
                    quantity=amt,
                    avg_entry_price=entry_price,
                    current_price=mark_price,
                    unrealized_pnl=unrealized_pnl,
                    unrealized_pnl_pct=roe_pct,
                    leverage=leverage
                ))
            
            return positions
        except Exception as e:
            logger.error(f"Failed to fetch futures positions: {e}")
            return []


# =============================================================================
# FACTORY FUNCTION
# =============================================================================
async def create_binance_service_for_user(user_id: int, db) -> Optional[BinanceTradingService]:
    """
    Create a BinanceTradingService for a user using their stored API keys.
    
    Args:
        user_id: User ID
        db: Database session
        
    Returns:
        BinanceTradingService instance or None if keys not configured
    """
    from sqlalchemy import text
    
    # Get user's encrypted API keys
    result = await db.execute(
        text("SELECT binance_api_key, binance_api_secret FROM users WHERE id = :user_id"),
        {"user_id": user_id}
    )
    row = result.fetchone()
    
    if not row or not row.binance_api_key or not row.binance_api_secret:
        logger.warning(f"User {user_id} has no Binance API keys configured")
        return None
    
    # Decrypt API keys
    try:
        api_key = CryptoService.decrypt(row.binance_api_key)
        api_secret = CryptoService.decrypt(row.binance_api_secret)
    except Exception as e:
        logger.error(f"Failed to decrypt API keys for user {user_id}: {e}")
        return None
    
    return BinanceTradingService(api_key, api_secret)
