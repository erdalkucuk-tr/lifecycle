#!/usr/bin/env python3
import os
import sys
import shutil
import zipfile
import re
import logging
from datetime import datetime
from pathlib import Path

# =============================================================================
# LIFECYCLE STANDALONE BACKUP SYSTEM v2.0
# =============================================================================
# Bu script tamamen bağımsızdır. Hiçbir dış modüle (shared vb.) ihtiyaç duymaz.
# Sadece "Saf" uygulama kodlarını yedekler, çöpleri (cache, modules) dışlar.
# =============================================================================

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("backup")

# Project Root and Backup Target
SOURCE_DIR = Path("d:/lifecycle")
BACKUP_DIR = Path("d:/lifecycle-YEDEK")

# Directories to EXCLUDE (To keep backup light and clean)
EXCLUDE_DIRS = {
    "node_modules",
    "lifecycle-YEDEK",
    ".git",
    ".next",
    "target",
    "__pycache__",
    ".pytest_cache",
    "venv",
    ".cache",
    "dist",
    "build",
    "logs",
    "temp",
    "data"
}

def get_next_backup_number(backup_dir: Path) -> int:
    """Yedekleme numarasını belirle"""
    if not backup_dir.exists():
        return 1
    max_num = 0
    pattern = re.compile(r"lifecycle_(\d+)\.zip")
    for filename in os.listdir(backup_dir):
        match = pattern.match(filename)
        if match:
            num = int(match.group(1))
            if num > max_num:
                max_num = num
    return max_num + 1

def is_excluded(name: str) -> bool:
    """Dosya veya klasör dışlanmalı mı?"""
    return name in EXCLUDE_DIRS

def main():
    logger.info("=" * 60)
    logger.info("🚀 LIFECYCLE STANDALONE BACKUP SYSTEM")
    logger.info("=" * 60)
    
    # 1. Hazırlık
    if not BACKUP_DIR.exists():
        BACKUP_DIR.mkdir(parents=True)
        logger.info(f"📂 Created backup directory: {BACKUP_DIR}")
    
    backup_num = get_next_backup_number(BACKUP_DIR)
    num_str = str(backup_num).zfill(3)
    zip_name = f"lifecycle_{num_str}.zip"
    zip_path = BACKUP_DIR / zip_name
    
    logger.info(f"📦 Starting Backup #{backup_num}")
    logger.info(f"   Source: {SOURCE_DIR}")
    logger.info(f"   Target: {zip_path}")

    # 2. ZIP Oluşturma
    try:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            file_count = 0
            for root, dirs, files in os.walk(SOURCE_DIR):
                # Dışlanacak klasörleri temizle (dirs listesini yerinde değiştirerek os.walk'u etkileriz)
                dirs[:] = [d for d in dirs if not is_excluded(d)]
                
                for file in files:
                    if is_excluded(file):
                        continue
                        
                    file_path = Path(root) / file
                    # ZIP içindeki göreceli yolu belirle
                    relative_path = file_path.relative_to(SOURCE_DIR)
                    
                    try:
                        zipf.write(file_path, relative_path)
                        file_count += 1
                    except Exception as e:
                        logger.warning(f"   [SKIP] Could not add {file}: {e}")

        # 3. Sonuç
        size_mb = zip_path.stat().st_size / (1024 * 1024)
        logger.info(f"\n✅ Backup Complete!")
        logger.info(f"   - Files archived: {file_count}")
        logger.info(f"   - Package size: {size_mb:.2f} MB")
        logger.info(f"   - Location: {zip_path}")

    except Exception as e:
        logger.error(f"❌ Backup Failed: {e}")
        if zip_path.exists():
            zip_path.unlink()
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())