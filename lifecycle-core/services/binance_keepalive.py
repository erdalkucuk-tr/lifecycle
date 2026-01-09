""" # TODO: Clean up frustration markers
╔══════════════════════════════════════════════════════════════════════════════╗
║                    BINANCE KEEPALIVE SERVICE                                 ║
║         Bot durumundan BAĞIMSIZ sürekli Binance API bağlantısı               ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Merkezi konfigürasyon ile entegre edilmiştir.                               ║
║  - Startup'ta otomatik bağlantı kurulur                                      ║
║  - Her 300 saniyede bağlantı kontrol edilir (IP ban koruması)                ║
║  - Bağlantı koparsa otomatik yeniden bağlanır                                ║
║  - Bot başlatılmasa bile balance/positions erişilebilir                      ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import sys
import os
from typing import Optional
from datetime import datetime
# =============================================================================
# MERKEZI KONFİGÜRASYON
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_binance_credentials,
    BINANCE_KEEPALIVE_CONFIG,
)
logger = logging.getLogger("binance-keepalive")
class BinanceKeepaliveService:
    """
    Binance API bağlantısını bot durumundan bağımsız olarak sürekli aktif tutar.
    """
    def __init__(self):
        self._is_connected = False
        self._last_check = None
        self._reconnect_attempts = 0
        # Config from central config (merkezi config ile senkronize)
        config = BINANCE_KEEPALIVE_CONFIG
        self._max_reconnect_attempts = config.get("max_reconnect_attempts", 5) # TODO: Extract Magic Number to Constant
        self._check_interval = config.get(
            "check_interval_seconds", 300 # TODO: Extract Magic Number to Constant
        )  # 300s - IP ban koruması
        self._reconnect_delay = config.get("reconnect_delay_seconds", 10)
        self._auto_reconnect = config.get("auto_reconnect", True)
        self._enabled = config.get("enabled", True)
        self._task: Optional[asyncio.Task] = None
        self._spot_service = None
        self._futures_service = None
        # Track individual health
        self._spot_ok = False
        self._futures_ok = False
        self._last_error = None
    @property
    def is_connected(self) -> bool:
        """Automated docstring for is_connected."""
        return self._is_connected
    @property
    def last_check(self) -> Optional[datetime]:
        """Automated docstring for last_check."""
        return self._last_check
    @property
    def running(self) -> bool:
        """Keepalive döngüsünün çalışıp çalışmadığını kontrol eder."""
        return self._task is not None and not self._task.done()
    @property
    def spot_active(self) -> bool:
        """Spot bağlantısının aktif olup olmadığını kontrol eder."""
        return self._spot_service is not None and self._spot_ok
    @property
    def futures_active(self) -> bool:
        """Futures bağlantısının aktif olup olmadığını kontrol eder."""
        return self._futures_service is not None and self._futures_ok
    async def initialize(self) -> bool:
        """
        Binance API bağlantısını başlat.
        Bot durumundan BAĞIMSIZ - sistem başlangıcında çağrılır.
        """
        try:
            from services.binance_trading import (
                BinanceTradingService,
                BinanceFuturesService,
            )
            # Merkezi config'den API keys al
            creds = get_binance_credentials()
            api_key = creds["api_key"]
            api_secret = creds["api_secret"]
            futures_enabled = BINANCE_KEEPALIVE_CONFIG["futures_enabled"]
            if not api_key or not api_secret:
                logger.error(
                    f"[{datetime.utcnow().isoformat()}] ❌ BINANCE API: Keys not configured"
                )
                return False
            # Spot service (öncelikli)
            spot_ok = False
            try:
                self._spot_service = BinanceTradingService(api_key, api_secret)
                spot_ok = await self._spot_service.test_connection()
                if spot_ok:
                    logger.info(
                        f"[{datetime.utcnow().isoformat()}] ✅ BINANCE SPOT API: Connected successfully"
                    )
                else:
                    logger.error(
                        f"[{datetime.utcnow().isoformat()}] ❌ BINANCE SPOT API: Connection failed"
                    )
            except Exception as e:
                logger.error(
                    f"[{datetime.utcnow().isoformat()}] ❌ BINANCE SPOT API: {e}"
                )
                spot_ok = False
            # Futures service (sadece futures_enabled=True ise)
            futures_ok = False
            if futures_enabled:
                try:
                    self._futures_service = BinanceFuturesService(api_key, api_secret)
                    futures_ok = await self._futures_service.test_connection()
                    if futures_ok:
                        logger.info(
                            f"[{datetime.utcnow().isoformat()}] ✅ BINANCE FUTURES API: Connected successfully"
                        )
                    else:
                        logger.error(
                            f"[{datetime.utcnow().isoformat()}] ❌ BINANCE FUTURES API: Connection failed"
                        )
                except Exception as e:
                    logger.error(
                        f"[{datetime.utcnow().isoformat()}] ❌ BINANCE FUTURES API: {e}"
                    )
                    self._futures_service = None
            else:
                logger.info(
                    f"[{datetime.utcnow().isoformat()}] ℹ️ BINANCE FUTURES API: Disabled in config"
                )
            self._spot_ok = spot_ok
            self._futures_ok = futures_ok
            self._is_connected = spot_ok or futures_ok
            self._last_check = datetime.utcnow()
            self._reconnect_attempts = 0
            if not self._is_connected:
                self._last_error = "All Binance connections failed (Spot & Futures)"
            elif not spot_ok or (futures_enabled and not futures_ok):
                self._last_error = (
                    f"Partial connection: Spot={spot_ok}, Futures={futures_ok}"
                )
            else:
                self._last_error = None
            if self._is_connected:
                logger.info(
                    f"[{datetime.utcnow().isoformat()}] ✅ BINANCE KEEPALIVE: Active (Spot: {spot_ok}, Futures: {futures_ok})"
                )
            else:
                logger.error(
                    f"[{datetime.utcnow().isoformat()}] ❌ BINANCE KEEPALIVE: All connections failed"
                )
            return self._is_connected
        except Exception as e:
            logger.error(
                f"[{datetime.utcnow().isoformat()}] ❌ BINANCE KEEPALIVE: Initialization failed - {e}"
            )
            self._is_connected = False
            return False
    async def check_connection(self) -> bool:
        """Bağlantı durumunu kontrol et."""
        try:
            # Merkezi konfigürasyon kullan
            futures_enabled = BINANCE_KEEPALIVE_CONFIG["futures_enabled"]
            if not self._spot_service and not self._futures_service:
                return await self.initialize()
            spot_ok = False
            futures_ok = False
            if self._spot_service:
                try:
                    spot_ok = await self._spot_service.test_connection()
                except Exception as e:
                    logger.debug(
                        f"[{datetime.utcnow().isoformat()}] Spot check failed: {e}"
                    )
            if self._futures_service and futures_enabled:
                try:
                    futures_ok = await self._futures_service.test_connection()
                except Exception as e:
                    logger.debug(
                        f"[{datetime.utcnow().isoformat()}] Futures check failed: {e}"
                    )
            self._spot_ok = spot_ok
            self._futures_ok = futures_ok
            self._is_connected = spot_ok or futures_ok
            self._last_check = datetime.utcnow()
            if not self._is_connected:
                self._last_error = "All Binance connections failed"
            elif not spot_ok or (futures_enabled and not futures_ok):
                self._last_error = (
                    f"Partial connection: Spot={spot_ok}, Futures={futures_ok}"
                )
            else:
                self._last_error = None
            # Log connection status periodically
            logger.info(
                f"[{datetime.utcnow().isoformat()}] 🔄 BINANCE KEEPALIVE: Health check (Spot: {spot_ok}, Futures: {futures_ok})"
            )
            return self._is_connected
        except Exception as e:
            logger.error(
                f"[{datetime.utcnow().isoformat()}] ❌ BINANCE KEEPALIVE: Check failed - {e}"
            )
            self._is_connected = False
            return False
    async def reconnect(self) -> bool:
        """Bağlantı koparsa yeniden bağlan."""
        if self._reconnect_attempts >= self._max_reconnect_attempts:
            logger.error(
                f"❌ Max reconnect attempts ({self._max_reconnect_attempts}) reached"
            )
            return False
        self._reconnect_attempts += 1
        logger.info(
            f"🔄 Binance reconnect attempt {self._reconnect_attempts}/{self._max_reconnect_attempts}"
        )
        # Servisleri sıfırla
        self._spot_service = None
        self._futures_service = None
        # Yeniden başlat
        success = await self.initialize()
        if success:
            self._reconnect_attempts = 0
        return success
    async def start_keepalive_loop(self):
        """
        Sürekli bağlantı kontrolü döngüsü.
        Bot durumundan BAĞIMSIZ çalışır.
        """
        if not self._enabled:
            logger.info("Binance Keepalive disabled in config")
            return
        logger.info("🔌 Binance Keepalive loop started")
        while True:
            try:
                await asyncio.sleep(self._check_interval)
                is_ok = await self.check_connection()
                if not is_ok and self._auto_reconnect:
                    logger.warning("⚠️ Binance connection lost, attempting reconnect...")
                    await asyncio.sleep(self._reconnect_delay)
                    await self.reconnect()
                else:
                    logger.debug(f"✅ Binance Keepalive: OK at {self._last_check}")
            except asyncio.CancelledError:
                logger.info("🛑 Binance Keepalive loop cancelled")
                break
            except Exception as e:
                logger.error(f"Binance Keepalive loop error: {e}")
                await asyncio.sleep(self._reconnect_delay)
    def start(self):
        """Keepalive task'ı başlat."""
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self.start_keepalive_loop())
        return self._task
    async def stop(self):
        """Keepalive task'ı durdur."""
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError as e:  # nosec B110
                logger.debug(f"Handled exception: {e}")
        logger.info("🛑 Binance Keepalive stopped")
    def get_status(self) -> dict:
        """Bağlantı durumu bilgisi."""
        return {
            "connected": self._is_connected,
            "last_check": self._last_check.isoformat() if self._last_check else None,
            "reconnect_attempts": self._reconnect_attempts,
            "spot_available": self._spot_ok,
            "futures_available": self._futures_ok,
            "last_error": self._last_error,
        }
# Singleton instance
_keepalive_service: Optional[BinanceKeepaliveService] = None
def get_binance_keepalive() -> BinanceKeepaliveService:
    """Get or create the Binance keepalive service singleton."""
    global _keepalive_service
    if _keepalive_service is None:
        _keepalive_service = BinanceKeepaliveService()
    return _keepalive_service