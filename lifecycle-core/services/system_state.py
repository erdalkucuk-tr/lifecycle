"""
System State Configuration
"""

# =============================================================================
# SYSTEM CONFIGURATION (In-memory for demo, use DB in production)
# =============================================================================
_system_config = {
    "maintenance_mode": False,
    "maintenance_message": "Sistem bakımda. Lütfen daha sonra tekrar deneyin.",
    "max_concurrent_users": 1000,
    "trading_enabled": True,
    "new_registrations_enabled": True,
    "demo_mode": True,
    "api_rate_limit": 100,
    "telegram_alerts_enabled": True,
    "auto_backup_enabled": True,
    "last_backup": None,
    "version": "1.0.0"
}
