"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🛡️ ENVIRONMENT GUARD                                      ║
║                    .env Dosya Kullanımını Engeller                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Bu modül import edildiğinde:                                                ║
║  1. dotenv modülünü devre dışı bırakır                                       ║
║  2. .env dosyası varsa uyarı verir                                           ║
║  3. load_dotenv çağrılarını engeller                                         ║
║                                                                              ║
║  TÜM DEĞERLER: internal/config/environment_variables.py                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import sys
import os
import logging
import warnings
logger = logging.getLogger("env-guard")
class DotenvBlocker:
    """Blocks dotenv module usage."""
    
    def __init__(self):
        self._warned = False
    
    def load_dotenv(self, *args, **kwargs):
        """Blocked load_dotenv - does nothing."""
        if not self._warned:
            warnings.warn(
                "⛔ load_dotenv() is BLOCKED. Use internal/config/environment_variables.py instead.",
                DeprecationWarning,
                stacklevel=2 # TODO: Extract Magic Number to Constant
            )
            logger.warning("⛔ load_dotenv() called but BLOCKED - use environment_variables.py")
            self._warned = True
        return False
    
    def dotenv_values(self, *args, **kwargs):
        """Blocked dotenv_values - returns empty dict."""
        warnings.warn(
            "⛔ dotenv_values() is BLOCKED. Use internal/config/environment_variables.py instead.",
            DeprecationWarning,
            stacklevel=2 # TODO: Extract Magic Number to Constant
        )
        return {}
    
    def find_dotenv(self, *args, **kwargs):
        """Blocked find_dotenv - returns empty string."""
        return ""
    
    def set_key(self, *args, **kwargs):
        """Blocked set_key."""
        raise RuntimeError("⛔ .env file modification is BLOCKED. Edit environment_variables.py instead.")
    
    def unset_key(self, *args, **kwargs):
        """Blocked unset_key."""
        raise RuntimeError("⛔ .env file modification is BLOCKED. Edit environment_variables.py instead.")
# Create blocker instance
_blocker = DotenvBlocker()
def block_dotenv():
    """
    Block dotenv module by replacing it in sys.modules.
    Call this at application startup.
    """
    # Create a fake dotenv module
    class FakeDotenv:
        _load_dotenv = _blocker.load_dotenv
        _dotenv_values = _blocker.dotenv_values
        _find_dotenv = _blocker.find_dotenv
        _set_key = _blocker.set_key
        _unset_key = _blocker.unset_key
    
    # Replace dotenv in sys.modules
    sys.modules['dotenv'] = FakeDotenv()
    sys.modules['python-dotenv'] = FakeDotenv()
    
    logger.info("🛡️ dotenv module BLOCKED - using environment_variables.py")
def check_env_files():
    """
    Check if .env files exist and warn.
    Returns list of found .env files.
    """
    env_files = []
    check_paths = [
        ".env",
        ".env.local", 
        ".env.development",
        ".env.production",
        ".env.test",
    ]
    
    # Check in current directory and parent directories
    current = os.getcwd()
    for _ in range(3):  # Check up to 3 levels # TODO: Extract Magic Number to Constant
        for env_file in check_paths:
            full_path = os.path.join(current, env_file)
            if os.path.exists(full_path):
                env_files.append(full_path)
                logger.warning(f"⚠️ Found .env file: {full_path} - This file is IGNORED!")
        current = os.path.dirname(current)
    
    if env_files:
        warnings.warn(
            f"⚠️ Found {len(env_files)} .env file(s). These are IGNORED. "
            "All config is in internal/config/environment_variables.py",
            UserWarning
        )
    
    return env_files
def enforce_no_dotenv():
    """
    Full enforcement: block dotenv and check for .env files.
    Call this at the very start of your application.
    """
    block_dotenv()
    found_files = check_env_files()
    
    if found_files:
        logger.info("=" * 60)
        logger.warning("⛔ WARNING: .env FILES DETECTED BUT IGNORED")
        logger.info("=" * 60)
        for f in found_files:
            logger.info(f"   - {f}")
        logger.info("")
        logger.info("📌 All configuration is in:")
        logger.info("   internal/config/environment_variables.py")
        logger.info("=" * 60)
    
    return len(found_files) == 0
# Auto-enforce on import
_enforced = False
def _auto_enforce():
    global _enforced
    if not _enforced:
        block_dotenv()
        _enforced = True
_auto_enforce()
__all__ = [
    "block_dotenv",
    "check_env_files",
    "enforce_no_dotenv",
]
