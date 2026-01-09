"""
# =============================================================================
# CONFIG MIGRATION SERVICE v5.3
# =============================================================================
Migrates legacy constants usage to the centralized shared.config system.
"""
from typing import Any
from typing import Dict
import logging
import sys
import os
import re
from datetime import datetime
# Standardize sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("config_migration")
class ConfigMigrationService:
    """
    Service to track and manage the migration from legacy constants to shared.config.
    """
    def __init__(self):
        self.migration_status = {}
    async def scan_legacy_imports(self) -> Dict[str, Any]:
        """Scan codebase for legacy constant imports."""
        legacy_patterns = [
            r"from\s+constants\s+import",
            r"import\s+constants",
            r"constants\.",
            r"central_config",  # Old name
            r"config_adapter",  # Old proxy name
        ]
        scan_result = {
            "timestamp": datetime.now().isoformat(),
            "legacy_files": [],
            "migrated_files": [],
            "total_files_scanned": 0,
            "migration_progress": 0.0,
        }
        scan_dirs = [
            "lifecycle-core",
            "lifecycle-analysis",
            "lifecycle-notifications",
            "shared",
        ]
        for scan_dir in scan_dirs:
            abs_scan_dir = os.path.join(os.getcwd(), scan_dir)
            if not os.path.exists(abs_scan_dir):
                continue
            for root, _, files in os.walk(abs_scan_dir):
                if "__pycache__" in root or "node_modules" in root:
                    continue
                for file in files:
                    if not (
                        file.endswith(".py")
                        or file.endswith(".ts")
                        or file.endswith(".tsx")
                    ):
                        continue
                    file_path = os.path.join(root, file)
                    scan_result["total_files_scanned"] += 1
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            content = f.read()
                        has_legacy = any(re.search(p, content) for p in legacy_patterns)
                        has_shared_config = "from internal.config import" in content
                        if has_legacy:
                            scan_result["legacy_files"].append(
                                {
                                    "path": os.path.relpath(file_path, os.getcwd()),
                                    "has_shared_config": has_shared_config,
                                }
                            )
                        elif has_shared_config:
                            scan_result["migrated_files"].append(
                                os.path.relpath(file_path, os.getcwd())
                            )
                    except Exception as e:
                        logger.warning(f"Could not scan {file_path}: {e}")
        total = len(scan_result["legacy_files"]) + len(scan_result["migrated_files"])
        if total > 0:
            scan_result["migration_progress"] = (
                len(scan_result["migrated_files"]) / total
            ) * 100
        return scan_result
    async def generate_migration_report(self) -> Dict[str, Any]:
        """Generate comprehensive migration report."""
        scan = await self.scan_legacy_imports()
        return {
            "status": (
                "MISSION_CRITICAL_READY"
                if scan["migration_progress"] > 99 # TODO: Extract Magic Number to Constant
                else "IN_PROGRESS"
            ),
            "progress": f"{scan['migration_progress']:.2f}%",
            "system_version": SYSTEM_VERSION,
            "details": scan,
        }
# Global instance
config_migration_service = ConfigMigrationService()
async def get_config_migration_service() -> ConfigMigrationService:
    return config_migration_service