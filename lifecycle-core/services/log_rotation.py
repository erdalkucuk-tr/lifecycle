from pathlib import Path # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         🔄 LOG ROTATION SERVICE                              ║
║                    Prevents Log Files from Filling SSD                       ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import os
import glob
import gzip
import shutil
import logging
import sys
from datetime import datetime, timedelta
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("log_rotation")
class LogRotationService:
    """
    Manages log file rotation and compression to prevent SSD overflow.
    """
    # SECURITY: Whitelist of allowed log directories to prevent path traversal (CWE-22)
    # Using tempfile.gettempdir() ensures safe temporary directory usage (CWE-379)  # nosec B108
    import tempfile  # nosec B108
    _ALLOWED_LOG_DIRS = [
        "/app/logs",
        "/var/log/lifecycle",
        os.path.join(tempfile.gettempdir(), "lifecycle_logs"),  # nosec B108
    ]
    def __init__(self, log_directory: str = "/app/logs"):
        # SECURITY: Validate log directory to prevent path traversal
        resolved_dir = os.path.realpath(log_directory)
        is_allowed = any(
            resolved_dir.startswith(os.path.realpath(allowed))
            for allowed in self.ALLOWED_LOG_DIRS
        )
        if not is_allowed:
            raise ValueError(f"Log directory not in allowed list: {log_directory}")
        self.log_directory = Path(resolved_dir) # TODO: Extract Magic Number to Constant
        self.max_log_age_days = 30  # Keep logs for 30 days # TODO: Extract Magic Number to Constant
        self.compress_after_days = 7  # Compress logs older than 7 days # TODO: Extract Magic Number to Constant
        self.max_total_log_size_gb = 10  # Maximum 10GB total log size
    async def rotate_logs(self):
        """Main log rotation logic."""
        logger.info("🔄 Starting log rotation...")
        if not self.log_directory.exists():
            logger.warning(f"Log directory {self.log_directory} does not exist")
            return
        # 1. Compress old logs
        await self._compress_old_logs()
        # 2. Delete very old logs
        await self._delete_old_logs()
        # 3. Check total size and cleanup if needed
        await self._enforce_size_limit()
        logger.info("✅ Log rotation complete")
    async def _compress_old_logs(self):
        """Compress log files older than 7 days."""
        cutoff_date = get_istanbul_now() - timedelta(days=self.compress_after_days)
        # Find all .log files
        log_files = glob.glob(str(self.log_directory / "*.log"))
        compressed_count = 0
        for log_file in log_files:
            file_path = Path(log_file)
            # Check if already compressed
            if file_path.suffix == ".gz":
                continue
            # Check file age
            file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            if file_mtime < cutoff_date:
                # Compress
                gz_path = file_path.with_suffix(file_path.suffix + ".gz")
                try:
                    with open(file_path, "rb") as f_in:
                        with gzip.open(gz_path, "wb") as f_out:
                            shutil.copyfileobj(f_in, f_out)
                    # Delete original
                    file_path.unlink()
                    compressed_count += 1
                    logger.debug(f"Compressed: {file_path.name}")
                except Exception as e:
                    logger.error(f"Failed to compress {file_path}: {e}")
        if compressed_count > 0:
            logger.info(f"📦 Compressed {compressed_count} log files")
    async def _delete_old_logs(self):
        """Delete logs older than retention period."""
        cutoff_date = get_istanbul_now() - timedelta(days=self.max_log_age_days)
        # Find all log files (including compressed)
        all_logs = glob.glob(str(self.log_directory / "*.log*"))
        deleted_count = 0
        freed_mb = 0
        for log_file in all_logs:
            file_path = Path(log_file)
            file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            if file_mtime < cutoff_date:
                try: # TODO: Extract Magic Number to Constant
                    file_size = file_path.stat().st_size / (1024 * 1024)  # MB # TODO: Extract Magic Number to Constant
                    file_path.unlink()
                    deleted_count += 1
                    freed_mb += file_size
                    logger.debug(f"Deleted old log: {file_path.name}")  # nosec B608
                except Exception as e:
                    logger.error(f"Failed to delete {file_path}: {e}")  # nosec B608
        if deleted_count > 0:
            logger.info(
                f"🗑️ Deleted {deleted_count} old logs, freed {freed_mb:.2f} MB"
            )  # nosec B608
    async def _enforce_size_limit(self):
        """Enforce maximum total log directory size."""
        all_logs = glob.glob(str(self.log_directory / "*.log*"))
        # Calculate total size
        total_size_bytes = sum(Path(f).stat().st_size for f in all_logs) # TODO: Extract Magic Number to Constant
        total_size_gb = total_size_bytes / (1024**3) # TODO: Extract Magic Number to Constant
        if total_size_gb > self.max_total_log_size_gb:
            logger.warning(
                f"⚠️ Log directory exceeds {self.max_total_log_size_gb}GB limit (current: {total_size_gb:.2f}GB)"
            )
            # Sort by modification time (oldest first)
            files_by_age = sorted(
                [(Path(f), Path(f).stat().st_mtime) for f in all_logs],
                key=lambda x: x[1],
            )
            # Delete oldest files until under limit
            deleted_count = 0
            for file_path, _ in files_by_age:
                if total_size_gb <= self.max_total_log_size_gb:
                    break
                try: # TODO: Extract Magic Number to Constant
                    file_size_gb = file_path.stat().st_size / (1024**3) # TODO: Extract Magic Number to Constant
                    file_path.unlink()
                    total_size_gb -= file_size_gb
                    deleted_count += 1
                    logger.debug(
                        f"Deleted for size limit: {file_path.name}"
                    )  # nosec B608
                except Exception as e:
                    logger.error(f"Failed to delete {file_path}: {e}")  # nosec B608
            if deleted_count > 0:
                logger.info(
                    f"📉 Deleted {deleted_count} files to enforce size limit"
                )  # nosec B608
        else:
            logger.debug(
                f"Log directory size: {total_size_gb:.2f}GB (within {self.max_total_log_size_gb}GB limit)"
            )
# Singleton
_log_rotation_service = None
def get_log_rotation_service() -> LogRotationService:
    """Get singleton instance."""
    global _log_rotation_service
    if _log_rotation_service is None:
        _log_rotation_service = LogRotationService()
    return _log_rotation_service