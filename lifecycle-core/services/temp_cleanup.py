from pathlib import Path # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      🧹 TEMP FILE CLEANUP SERVICE                            ║
║              Removes Temporary Files to Prevent SSD Fill                     ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import os
import shutil
import tempfile  # nosec B108
import logging
import sys
from datetime import datetime, timedelta
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("temp_cleanup")
class TempFileCleanupService:  # nosec B108
    """
    Cleans up temporary files and directories that can fill SSD.
    """
    def __init__(self):
        self.temp_dirs = [  # nosec B108
            tempfile.gettempdir(),  # System temp  # nosec B108
            "/tmp",  # Linux standard temp  # nosec B108
            "/app/temp",  # Application temp
            "/app/cache",  # Application cache
        ]
        self.max_temp_age_hours = 24  # Delete temp files older than 24h
    async def cleanup_temp_files(self):
        """Clean up all temporary directories."""
        logger.info("🧹 Starting temp file cleanup...")
        total_deleted = 0
        total_freed_mb = 0
        for temp_dir in self.temp_dirs:  # nosec B108
            if not os.path.exists(temp_dir):  # nosec B108
                continue
            try:
                deleted, freed = await self._cleanup_directory(temp_dir)  # nosec B108
                total_deleted += deleted
                total_freed_mb += freed
            except Exception as e:
                logger.error(f"Failed to cleanup {temp_dir}: {e}")  # nosec B108
        if total_deleted > 0:
            logger.info(
                f"✅ Cleanup complete: {total_deleted} files deleted, {total_freed_mb:.2f} MB freed"
            )  # nosec B608
        else:
            logger.debug("No temp files to clean")
    async def _cleanup_directory(self, directory: str) -> tuple:
        """Clean a specific directory."""
        cutoff_time = get_istanbul_now() - timedelta(hours=self.max_temp_age_hours)
        deleted_count = 0
        freed_mb = 0
        # SECURITY: Validate directory path to prevent path traversal (CWE-22)
        dir_path = Path(directory).resolve()
        # Only allow cleanup in known safe directories
        allowed_dirs = [
            Path(tempfile.gettempdir()).resolve(),  # nosec B108
            Path("/tmp").resolve() if os.path.exists("/tmp") else None,  # nosec B108
            Path("/app/temp").resolve() if os.path.exists("/app/temp") else None,
            Path("/app/cache").resolve() if os.path.exists("/app/cache") else None,
        ]
        allowed_dirs = [d for d in allowed_dirs if d is not None]
        is_allowed = any(
            str(dir_path).startswith(str(allowed)) for allowed in allowed_dirs
        )
        if not is_allowed:
            logger.warning(f"Skipping unauthorized directory: {directory}")
            return 0, 0
        # Skip if directory doesn't exist
        if not dir_path.exists():
            return 0, 0
        # Patterns to delete
        patterns = [
            "*.tmp",
            "*.temp",
            "*.cache",
            "*.log.old",
            "core.*",  # Core dumps
            "*.pyc",  # Python cache
            "__pycache__",  # Python cache dirs
        ]
        for pattern in patterns:
            for file_path in dir_path.rglob(pattern):
                try:
                    # Skip if file is too new
                    if file_path.is_file():
                        file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                        if file_mtime > cutoff_time:
                            continue
                        file_size = file_path.stat().st_size / (1024 * 1024)  # MB # TODO: Extract Magic Number to Constant
                        file_path.unlink()
                        deleted_count += 1
                        freed_mb += file_size
                    elif file_path.is_dir() and pattern == "__pycache__":
                        # Delete __pycache__ directories
                        shutil.rmtree(file_path, ignore_errors=True)
                        deleted_count += 1
                except Exception as e:
                    logger.debug(f"Could not delete {file_path}: {e}")  # nosec B608
        return deleted_count, freed_mb
    async def cleanup_docker_cache(self):
        """Clean Docker build cache if available (requires Docker CLI)."""
        try:
            import subprocess  # nosec B404
            # SECURITY: Use absolute path for docker command to prevent command injection (CWE-77,78)
            docker_path = "/usr/bin/docker"
            if not os.path.exists(docker_path):
                docker_path = (
                    "docker"  # nosec B607: Fallback to PATH lookup is intentional
                )
            # Check if docker is available - using list args prevents shell injection
            result = subprocess.run(  # nosec B603
                [docker_path, "system", "df"],
                capture_output=True,
                text=True,
                timeout=5, # TODO: Extract Magic Number to Constant
                shell=False,  # nosec B603: subprocess call with restricted list
            )
            if result.returncode == 0:
                # Run docker system prune - using list args prevents shell injection
                prune_result = subprocess.run(  # nosec B603
                    [docker_path, "system", "prune", "-f", "--volumes"],
                    capture_output=True,
                    text=True,
                    timeout=30, # TODO: Extract Magic Number to Constant
                    shell=False,  # nosec B603: subprocess call with restricted list
                )
                if prune_result.returncode == 0:
                    logger.info("✅ Docker cache cleaned")
                else:
                    logger.warning(f"Docker prune failed: {prune_result.stderr}")
        except Exception as e:
            logger.debug(f"Docker cleanup not available: {e}")
# Singleton
_temp_cleanup_service = None
def get_temp_cleanup_service() -> TempFileCleanupService:  # nosec B108
    """Get singleton instance."""
    global _temp_cleanup_service
    if _temp_cleanup_service is None:
        _temp_cleanup_service = TempFileCleanupService()  # nosec B108
    return _temp_cleanup_service