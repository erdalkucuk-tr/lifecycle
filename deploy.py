#!/usr/bin/env python3
import sys
import subprocess
import logging
from datetime import datetime
from pathlib import Path

COOLIFY_TOKEN = "3|YayeLHJtg5NS38R3TDV9CX1c6xQvNUQi2ILlJBrq0674cf0e"

# =============================================================================
# LIFECYCLE SIMPLE PUSHER v3.2
# =============================================================================
# Sadece GitHub'a push yapar. Coolify GitHub App otomatik derlemeyi başlatır.
# =============================================================================

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger("deploy")

PROJECT_ROOT = Path(__file__).parent.absolute()

def main():
    commit_msg = f"deploy: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    if len(sys.argv) > 1:
        commit_msg = " ".join(sys.argv[1:])

    logger.info(f"📝 Committing: {commit_msg}")
    subprocess.run(["git", "add", "."], cwd=PROJECT_ROOT)
    subprocess.run(["git", "commit", "-m", commit_msg], cwd=PROJECT_ROOT)

    logger.info("📤 Pushing to GitHub...")
    result = subprocess.run(["git", "push", "origin", "main", "--force"], cwd=PROJECT_ROOT)
    
    if result.returncode == 0:
        logger.info("✅ Push successful! Coolify should start automatically.")
    else:
        logger.error("❌ Push failed.")
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
