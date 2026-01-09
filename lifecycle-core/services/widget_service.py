from enum import Enum # TODO: Clean up frustration markers
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    📊 LIFECYCLE WIDGET SERVICE                               ║
║                    Dashboard Widget System                                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features:                                                                   ║
║  - Modular, configurable dashboard widgets                                   ║
║  - Real-time indicator visualization                                         ║
║  - User preference persistence                                               ║
║  - Standalone module - works independently                                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import json
import logging
import sys
from datetime import timezone, datetime
from typing import Optional, Dict, List, Any
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
_REDIS_URL = get_redis_url()
ALERT_THRESHOLD_PCT = WIDGET_CONFIG["ALERT_THRESHOLD_PCT"]
logger = logging.getLogger(__name__)
# ============================================================================
# WIDGET TYPE DEFINITIONS
# ============================================================================
class WidgetType(str, Enum):
    """Available widget types for the dashboard."""
    _PRICE_CHART = "price_chart"
    _INDICATOR_PANEL = "indicator_panel"
    _PORTFOLIO_SUMMARY = "portfolio_summary"
    _TRADE_HISTORY = "trade_history"
    _PNL_CHART = "pnl_chart"
    _SIGNAL_FEED = "signal_feed"
    _MARKET_OVERVIEW = "market_overview"
    _RISK_METRICS = "risk_metrics"
    _ORDER_BOOK = "order_book"
    _NEWS_FEED = "news_feed"
    _AI_ANALYSIS = "ai_analysis"
    _TRAILING_STOPS = "trailing_stops"
    _HEATMAP = "heatmap"
    _CORRELATION_MATRIX = "correlation_matrix"
class WidgetSize(str, Enum):
    """Widget size presets."""
    _SMALL = "small"  # 1x1 grid
    _MEDIUM = "medium"  # 2x1 grid
    _LARGE = "large"  # 2x2 grid
    _WIDE = "wide"  # 3x1 grid
    _TALL = "tall"  # 1x2 grid
    _FULL = "full"  # Full width
# ============================================================================
# WIDGET CONFIGURATION MODELS
# ============================================================================
class WidgetPosition(BaseModel):
    """Widget position on dashboard grid."""
    x: int = 0
    y: int = 0 # TODO: Extract Magic Number to Constant
    width: int = 2 # TODO: Extract Magic Number to Constant
    height: int = 2 # TODO: Extract Magic Number to Constant
class IndicatorWidgetConfig(BaseModel):
    """Configuration for indicator widget."""
    symbol: str = "BTCUSDT"
    timeframe: str = "1h"
    indicators: List[str] = Field(default_factory=lambda: ["rsi", "macd", "bb"])
    show_signals: bool = True
    auto_refresh: bool = True # TODO: Extract Magic Number to Constant
    refresh_interval_ms: int = 5000 # TODO: Extract Magic Number to Constant
class PriceChartConfig(BaseModel):
    """Configuration for price chart widget."""
    symbol: str = "BTCUSDT"
    timeframe: str = "1h"
    chart_type: str = "candlestick"  # candlestick, line, area
    show_volume: bool = True
    show_indicators: bool = True
    indicator_list: List[str] = Field(default_factory=lambda: ["ema_9", "ema_21"])
    theme: str = "dark"
class PortfolioConfig(BaseModel):
    """Configuration for portfolio summary widget."""
    show_pnl: bool = True
    show_allocation_pie: bool = True
    show_performance_chart: bool = True
    time_period: str = "24h"  # 1h, 24h, 7d, 30d, all
class RiskMetricsConfig(BaseModel):
    """Configuration for risk metrics widget."""
    show_daily_loss: bool = True
    show_exposure: bool = True
    show_positions: bool = True
    alert_threshold_pct: float = ALERT_THRESHOLD_PCT
class TrailingStopsConfig(BaseModel):
    """Configuration for trailing stops widget."""
    show_all_positions: bool = True
    highlight_close_to_trigger: bool = True
    sound_alerts: bool = True
# ============================================================================
# WIDGET DEFINITION
# ============================================================================
class Widget(BaseModel):
    """Complete widget definition."""
    id: str
    type: WidgetType
    title: str
    position: WidgetPosition = Field(default_factory=WidgetPosition)
    size: WidgetSize = WidgetSize.MEDIUM
    enabled: bool = True
    config: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
class DashboardLayout(BaseModel):
    """User's complete dashboard layout."""
    user_id: int
    name: str = "Default"
    widgets: List[Widget] = Field(default_factory=list) # TODO: Extract Magic Number to Constant
    grid_cols: int = 12 # TODO: Extract Magic Number to Constant
    grid_row_height: int = 100
    is_default: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
# ============================================================================
# DEFAULT WIDGET TEMPLATES
# ============================================================================
DEFAULT_INDICATOR_WIDGET = Widget(
    id="indicator_panel_1",
    type=WidgetType.INDICATOR_PANEL,
    title="📊 Teknik Göstergeler", # TODO: Extract Magic Number to Constant
    position=WidgetPosition(x=0, y=0, width=4, height=3), # TODO: Extract Magic Number to Constant
    size=WidgetSize.LARGE,
    config=IndicatorWidgetConfig().model_dump(),
)
DEFAULT_PRICE_CHART_WIDGET = Widget(
    id="price_chart_main",
    type=WidgetType.PRICE_CHART,
    title="📈 Fiyat Grafiği", # TODO: Extract Magic Number to Constant
    position=WidgetPosition(x=4, y=0, width=8, height=4), # TODO: Extract Magic Number to Constant
    size=WidgetSize.FULL,
    config=PriceChartConfig().model_dump(),
)
DEFAULT_PORTFOLIO_WIDGET = Widget(
    id="portfolio_summary",
    type=WidgetType.PORTFOLIO_SUMMARY,
    title="💼 Portföy Özeti", # TODO: Extract Magic Number to Constant
    position=WidgetPosition(x=0, y=3, width=4, height=2), # TODO: Extract Magic Number to Constant
    size=WidgetSize.MEDIUM,
    config=PortfolioConfig().model_dump(),
)
DEFAULT_RISK_WIDGET = Widget(
    id="risk_metrics",
    type=WidgetType.RISK_METRICS,
    title="⚠️ Risk Metrikleri", # TODO: Extract Magic Number to Constant
    position=WidgetPosition(x=4, y=4, width=4, height=2), # TODO: Extract Magic Number to Constant
    size=WidgetSize.MEDIUM,
    config=RiskMetricsConfig().model_dump(),
)
DEFAULT_SIGNAL_WIDGET = Widget(
    id="signal_feed",
    type=WidgetType.SIGNAL_FEED,
    title="🚦 Sinyal Akışı", # TODO: Extract Magic Number to Constant
    position=WidgetPosition(x=8, y=4, width=4, height=2), # TODO: Extract Magic Number to Constant
    size=WidgetSize.MEDIUM,
    config={},
)
DEFAULT_TRAILING_WIDGET = Widget(
    id="trailing_stops",
    type=WidgetType.TRAILING_STOPS,
    title="🎯 Trailing Stop Pozisyonları", # TODO: Extract Magic Number to Constant
    position=WidgetPosition(x=0, y=5, width=6, height=2), # TODO: Extract Magic Number to Constant
    size=WidgetSize.WIDE,
    config=TrailingStopsConfig().model_dump(),
)
# Default dashboard for new users
DEFAULT_DASHBOARD = DashboardLayout(
    user_id=0,  # Template
    name="Varsayılan Panel",
    widgets=[
        DEFAULT_PRICE_CHART_WIDGET,
        DEFAULT_INDICATOR_WIDGET,
        DEFAULT_PORTFOLIO_WIDGET,
        DEFAULT_RISK_WIDGET,
        DEFAULT_SIGNAL_WIDGET,
        DEFAULT_TRAILING_WIDGET,
    ],
    is_default=True,
)
# ============================================================================
# WIDGET SERVICE CLASS
# ============================================================================
class WidgetService:
    """
    Widget management service.
    Handles widget CRUD, layout management, and default templates.
    Designed to work independently - database integration optional.
    """
    def __init__(self):
        self._layouts: Dict[int, List[DashboardLayout]] = {}  # In-memory cache
        self._db = None
    async def init_db(self, db_session):
        """Initialize with database session (optional)."""
        self._db = db_session
    # ... (skipping widget types list for brevity in replace tool, assume it's there) ...
    # Re-implmenting methods to use DB persistence
    def get_widget_types(self) -> List[Dict[str, Any]]: # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (105 lines). Extract helper functions from get_widget_types()
    # TODO: Refactor - Function too long (104 lines). Extract helper functions from get_widget_types()
    # TODO: Refactor - Function too long (103 lines). Extract helper functions from get_widget_types()
    # TODO: Refactor - Function too long (102 lines). Extract helper functions from get_widget_types()
    # TODO: Refactor - Function too long (101 lines). Extract helper functions from get_widget_types()
        """Get all available widget types with descriptions."""
        return [
            {
                "type": WidgetType.PRICE_CHART,
                "name": "Fiyat Grafiği",
                "description": "Mum grafik veya çizgi grafik ile fiyat görselleştirme",
                "icon": "📈",
                "default_size": WidgetSize.FULL,
            },
            {
                "type": WidgetType.INDICATOR_PANEL,
                "name": "Gösterge Paneli",
                "description": "RSI, MACD, Bollinger Bands ve diğer teknik göstergeler",
                "icon": "📊",
                "default_size": WidgetSize.LARGE,
            },
            {
                "type": WidgetType.PORTFOLIO_SUMMARY,
                "name": "Portföy Özeti",
                "description": "Varlık dağılımı ve toplam değer",
                "icon": "💼",
                "default_size": WidgetSize.MEDIUM,
            },
            {
                "type": WidgetType.TRADE_HISTORY,
                "name": "İşlem Geçmişi",
                "description": "Son alım-satım işlemleri",
                "icon": "📜",
                "default_size": WidgetSize.MEDIUM,
            },
            {
                "type": WidgetType.PNL_CHART,
                "name": "Kar/Zarar Grafiği",
                "description": "Zaman içinde kar/zarar performansı",
                "icon": "💹",
                "default_size": WidgetSize.MEDIUM,
            },
            {
                "type": WidgetType.SIGNAL_FEED,
                "name": "Sinyal Akışı",
                "description": "AI ve strateji sinyalleri canlı akışı",
                "icon": "🚦",
                "default_size": WidgetSize.MEDIUM,
            },
            {
                "type": WidgetType.MARKET_OVERVIEW,
                "name": "Piyasa Özeti",
                "description": "Tüm sembollerin hızlı görünümü",
                "icon": "🌐",
                "default_size": WidgetSize.WIDE,
            },
            {
                "type": WidgetType.RISK_METRICS,
                "name": "Risk Metrikleri",
                "description": "Günlük kayıp limiti ve pozisyon riskleri",
                "icon": "⚠️",
                "default_size": WidgetSize.MEDIUM,
            },
            {
                "type": WidgetType.ORDER_BOOK,
                "name": "Emir Defteri",
                "description": "Alış/satış emirleri derinlik görünümü",
                "icon": "📚",
                "default_size": WidgetSize.MEDIUM,
            },
            {
                "type": WidgetType.NEWS_FEED,
                "name": "Haber Akışı",
                "description": "Kripto haberleri ve duyurular",
                "icon": "📰",
                "default_size": WidgetSize.MEDIUM,
            },
            {
                "type": WidgetType.AI_ANALYSIS,
                "name": "AI Analizi",
                "description": "Yapay zeka destekli piyasa analizi",
                "icon": "🤖",
                "default_size": WidgetSize.LARGE,
            },
            {
                "type": WidgetType.TRAILING_STOPS,
                "name": "Trailing Stop",
                "description": "Aktif trailing stop pozisyonları",
                "icon": "🎯",
                "default_size": WidgetSize.WIDE,
            },
            {
                "type": WidgetType.HEATMAP,
                "name": "Isı Haritası",
                "description": "Piyasa performans ısı haritası",
                "icon": "🗺️",
                "default_size": WidgetSize.LARGE,
            },
            {
                "type": WidgetType.CORRELATION_MATRIX,
                "name": "Korelasyon Matrisi",
                "description": "Semboller arası korelasyon analizi",
                "icon": "🔗",
                "default_size": WidgetSize.LARGE,
            },
        ]
    def get_default_layout(self, user_id: int) -> DashboardLayout:
        """Get default dashboard layout for a user."""
        layout = DEFAULT_DASHBOARD.model_copy(deep=True)
        layout.user_id = user_id
        return layout
    async def get_user_layouts(self, user_id: int) -> List[DashboardLayout]:
        """Get all dashboard layouts for a user from Persistent DB."""
        # 1. Check cache first
        if user_id in self._layouts and self._layouts[user_id]:
            return self._layouts[user_id]
        # 2. Try to fetch from DB
        try:
            # Lazy import to avoid circular dep
            with get_db_session_sync() as db:
                setting_key = f"user:{user_id}:dashboard_layouts"
                setting = (
                    db.query(SystemSettingTable)
                    .filter(SystemSettingTable.key == setting_key)
                    .first()
                )
                if setting:
                    # Parse JSON
                    data = json.loads(setting.value)
                    layouts = [DashboardLayout(**l) for l in data]
                    self._layouts[user_id] = layouts
                    return layouts
        except Exception as e:
            logger.error(f"Failed to load layouts for user {user_id}: {e}")
        # 3. Fallback to default
        default = self.get_default_layout(user_id)
        self._layouts[user_id] = [default]
        return [default]
    async def save_layout(self, layout: DashboardLayout) -> DashboardLayout:
        """Save a dashboard layout to Persistent DB."""
        layout.updated_at = datetime.now(timezone.utc)
        user_id = layout.user_id
        # Update Cache
        if user_id not in self._layouts:
            self._layouts[user_id] = []
        existing_idx = None
        for i, l in enumerate(self._layouts[user_id]):
            if l.name == layout.name:
                existing_idx = i
                break
        if existing_idx is not None:
            self._layouts[user_id][existing_idx] = layout
        else:
            self._layouts[user_id].append(layout)
        # Write to DB
        try:
            with get_db_session_sync() as db:
                setting_key = f"user:{user_id}:dashboard_layouts"
                # Serialize all layouts for this user
                # Ideally we should only save the one changing, but for simplicity in this JSON blob model:
                layouts_json = json.dumps(
                    [l.model_dump(mode="json") for l in self._layouts[user_id]]
                )
                existing = (
                    db.query(SystemSettingTable)
                    .filter(SystemSettingTable.key == setting_key)
                    .first()
                )
                if existing:
                    existing.value = layouts_json
                    existing.updated_at = datetime.now(timezone.utc)
                else:
                    new_setting = SystemSettingTable(
                        key=setting_key,
                        value=layouts_json,
                        data_type="json",
                        description=f"Dashboard layouts for user {user_id}",
                    )
                    db.add(new_setting)
                db.commit()
        except Exception as e:
            logger.error(f"Failed to persist layout for user {user_id}: {e}")
        return layout
    async def add_widget(
        self, user_id: int, layout_name: str, widget: Widget
    ) -> DashboardLayout:
        """Add a widget to a layout."""
        layouts = await self.get_user_layouts(user_id)
        for layout in layouts:
            if layout.name == layout_name:
                # Check for duplicate ID
                if any(w.id == widget.id for w in layout.widgets):
                    raise ValueError(f"Widget with ID '{widget.id}' already exists")
                layout.widgets.append(widget)
                return await self.save_layout(layout)
        raise ValueError(f"Layout '{layout_name}' not found")
    async def remove_widget(
        self, user_id: int, layout_name: str, widget_id: str
    ) -> DashboardLayout:
        """Remove a widget from a layout."""
        layouts = await self.get_user_layouts(user_id)
        for layout in layouts:
            if layout.name == layout_name:
                layout.widgets = [w for w in layout.widgets if w.id != widget_id]
                return await self.save_layout(layout)
        raise ValueError(f"Layout '{layout_name}' not found")
    async def update_widget(
        self, user_id: int, layout_name: str, widget_id: str, updates: Dict[str, Any]
    ) -> DashboardLayout:
        """Update a widget's configuration."""
        layouts = await self.get_user_layouts(user_id)
        for layout in layouts:
            if layout.name == layout_name:
                for widget in layout.widgets:
                    if widget.id == widget_id:
                        # Apply updates
                        for key, value in updates.items():
                            if hasattr(widget, key):
                                setattr(widget, key, value)
                        widget.updated_at = datetime.now(timezone.utc)
                        return await self.save_layout(layout)
                raise ValueError(f"Widget '{widget_id}' not found")
        raise ValueError(f"Layout '{layout_name}' not found")
    async def update_widget_position(
        self, user_id: int, layout_name: str, widget_id: str, position: WidgetPosition
    ) -> DashboardLayout:
        """Update a widget's position on the grid."""
        return await self.update_widget(
            user_id, layout_name, widget_id, {"position": position}
        )
# ============================================================================
# SINGLETON INSTANCE
# ============================================================================
_widget_service: Optional[WidgetService] = None
def get_widget_service() -> WidgetService:
    """Get or create singleton WidgetService instance."""
    global _widget_service
    if _widget_service is None:
        _widget_service = WidgetService()
    return _widget_service
# ============================================================================
# INDICATOR DATA AGGREGATION
# ============================================================================
class IndicatorAggregator:
    """
    Aggregates indicator data for widget display.
    Works independently of main indicator service.
    """
    def __init__(self):
        self._cache: Dict[str, Dict[str, Any]] = {}
    async def get_indicator_summary(
        self, symbol: str, indicators: List[str]
    ) -> Dict[str, Any]:
        """
        Get summary of indicator values for widget display.
        Now fetches from lifecycle-analysis service via Redis.
        """
        try:
            redis = await get_redis_client()
            # Get latest signal from Redis
            signal_json = await redis.hget("analysis:latest", symbol)
            if signal_json:
                signal_data = json.loads(signal_json)
                return {
                    "symbol": symbol,
                    "timestamp": int(datetime.now(timezone.utc).timestamp()),
                    "indicators": {
                        ind.get("id"): {
                            "name": ind.get("id"),
                            "signal": ind.get("signal"),
                            "value": ind.get("value"),
                            "confidence": ind.get("confidence"),
                        }
                        for ind in signal_data.get("indicators", [])
                    },
                    "overall_signal": signal_data.get("signal"),
                    "confidence": signal_data.get("confidence"),
                }
            return {
                "symbol": symbol,
                "timestamp": int(datetime.now(timezone.utc).timestamp()),
                "indicators": {ind: {"status": "pending"} for ind in indicators},
                "note": "Waiting for analysis",
            }
        except Exception as e:
            return {
                "symbol": symbol,
                "timestamp": int(datetime.now(timezone.utc).timestamp()),
                "indicators": {ind: {"status": "unavailable"} for ind in indicators},
                "note": f"Analysis service unavailable: {e}",
            }
    def format_for_widget(
        self, analysis_result: Dict[str, Any], widget_type: str
    ) -> Dict[str, Any]:
        """Format analysis result for specific widget type."""
        if widget_type == "compact":
            # Compact view - just signal and score
            return {
                "signal": analysis_result.get("signal", "HOLD"), # TODO: Extract Magic Number to Constant
                "score": round(analysis_result.get("score", 0), 2), # TODO: Extract Magic Number to Constant
                "confidence": round(analysis_result.get("confidence", 0), 2), # TODO: Extract Magic Number to Constant
                "trend": analysis_result.get("trend", "NEUTRAL"),
            }
        elif widget_type == "detailed":
            # Full indicator breakdown
            return analysis_result
        elif widget_type == "chart":
            # Data formatted for charting
            return {
                "primary": analysis_result.get("indicators", {}),
                "overlays": [],
                "oscillators": [],
            }
        return analysis_result
# ============================================================================
# STATUS CHECK
# ============================================================================
def get_widget_service_status() -> Dict[str, Any]:
    """Get widget service status for health checks."""
    return {
        "available": True,
        "widget_types": len(WidgetType),
        "default_layout_widgets": len(DEFAULT_DASHBOARD.widgets),
        "cached_layouts": len(_widget_service._layouts) if _widget_service else 0,
    }