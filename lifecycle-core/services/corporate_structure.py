from typing import Dict
from dataclasses import dataclass
"""
Corporate Structure & Sitemap Module (v124.0 FULL SPECTRUM)
Defines the 15 Immutable Pages of Lifecycle OS.
Enforces Route Guards and Corporate Identity Rules.
THEME: Binance Yellow (#F3BA2F) & Deep Black (#0B0E11)
DOMAIN: lifecycle.tr
"""
@dataclass
class PageNode:
    path: str
    name: str
    access_level: str  # 'public', 'user', 'admin'
    requires_auth: bool
    requires_payment: bool
    description: str
class CorporateSitemap:
    """
    The Single Source of Truth for Frontend Routing and Backend Auth.
    Expanded to v124.0 with Operational & Analysis Pages.
    """
    def __init__(self): # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (133 lines). Extract helper functions from __init__()
    # TODO: Refactor - Function too long (132 lines). Extract helper functions from __init__()
    # TODO: Refactor - Function too long (131 lines). Extract helper functions from __init__()
    # TODO: Refactor - Function too long (130 lines). Extract helper functions from __init__()
    # TODO: Refactor - Function too long (129 lines). Extract helper functions from __init__()
        self.pages = [
            # 1. PUBLIC & SHOWCASE
            PageNode(
                "/",
                "Landing Page",
                "public",
                False,
                False,
                "Hybrid SEO/WS Landing. Vision & Live Stats.",
            ),
            # 2. ONBOARDING
            PageNode(
                "/auth/register",
                "Register",
                "public",
                False,
                False,
                "Profile creation and Instance provisioning.",
            ),
            PageNode(
                "/auth/login",
                "Login",
                "public",
                False,
                False,
                "Biometric/2FA Guarded Entry.",
            ),
            # 3. TRADING OPERATIONS (Action & Status)
            PageNode(
                "/trade/live",
                "Oracle HUD",
                "user",
                True,
                True,
                "Real-time Trading Desk. 13-Layer Analysis.",
            ),
            PageNode(
                "/trade/orders",
                "Order Manager",
                "user",
                True,
                True,
                "Active & Pending Orders. Cancel/Modify capabilities.",
            ),
            PageNode(
                "/trade/history",
                "Trade History",
                "user",
                True,
                True,
                "Execution logs, slippage reports, and fee breakdown.",
            ),
            # 4. FINANCIAL CORE (Money)
            PageNode(
                "/finance",
                "Wallet",
                "user",
                True,
                False,
                "Balance monitoring. 1/3 Reserve Lock visualization.",
            ),
            PageNode(
                "/finance/accounting",
                "PnL Reports",
                "user",
                True,
                False,
                "Net PnL, Tax Reports, Monthly Statements.",
            ),
            # 5. BOT INTELLIGENCE (Brain)
            PageNode(
                "/analysis/performance",
                "Performance Analytics",
                "user",
                True,
                True,
                "Win-Rate, Sharpe Ratio, Drawdown Charts.",
            ),
            PageNode(
                "/analysis/logs",
                "Decision Logs",
                "user",
                True,
                True,
                "AI reasoning logs. Why did the bot buy/sell?",
            ),
            # 6. CONFIGURATION
            PageNode(
                "/settings/bot",
                "Strategy Config",
                "user",
                True,
                False,
                "Leverage, Indicators, Symbol selection.",
            ),
            PageNode(
                "/settings/api",
                "API Vault",
                "user",
                True,
                False,
                "CHACHA20-POLY1305 Encrypted Key Storage.",
            ),
            PageNode(
                "/billing",
                "Subscription",
                "user",
                True,
                False,
                "Binance Pay QR & Time-lock management.",
            ),
            # 7. ADMIN SOVEREIGNTY
            PageNode(
                "/admin/users",
                "User Management",
                "admin",
                True,
                True,
                "Instance logic, Freeze/Limit controls.",
            ),
            PageNode(
                "/admin/system",
                "War Room",
                "admin",
                True,
                True,
                "Global Panic Button, Hardware Metrics (CPU Pinning).",
            ),
        ]
    def get_route_config(self) -> Dict[str, Dict]:
        """Automated docstring for get_route_config."""
        return {p.path: p.__dict__ for p in self.pages}
    def validate_access(self, path: str, user_role: str, has_paid: bool) -> bool:
        """
        Backend Middleware Logic for Route Guarding.
        """
        page = next((p for p in self.pages if p.path == path), None)
        if not page:
            return False  # 404
        if not page.requires_auth:
            return True
        if page.access_level == "admin" and user_role != "admin":
            return False
        if page.requires_payment and not has_paid and user_role != "admin":
            return False
        return True
_sitemap = None
def get_corporate_sitemap():
    """Automated docstring for get_corporate_sitemap."""
    global _sitemap
    if _sitemap is None:
        _sitemap = CorporateSitemap()
    return _sitemap