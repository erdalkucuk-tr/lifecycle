#!/usr/bin/env python3
import sys
import os
import subprocess
import logging
from datetime import datetime
from pathlib import Path

# =============================================================================
# LIFECYCLE SIMPLE DEPLOYER v3.0 (GitHub App Compatible)
# =============================================================================
# Bu script sadece Git operasyonlarını yönetir. 
# Coolify GitHub App kullandığınız için, push yapıldığı an Coolify otomatik 
# olarak derlemeyi başlatacaktır. Harici bir webbook/token ihtiyacı yoktur.
# =============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("deploy")

PROJECT_ROOT = Path(__file__).parent.absolute()
os.chdir(PROJECT_ROOT)

def run_command(cmd: list) -> tuple:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)

def main():
    logger.info("🚀 Starting Lightweight Push...")
    
    # 1. Mesaj Belirle
    commit_msg = f"deploy: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        commit_msg = sys.argv[1]

    # 2. Git Add & Commit
    logger.info(f"📝 Committing: {commit_msg}")
    run_command(["git", "add", "."])
    success, out = run_command(["git", "commit", "-m", commit_msg])
    
    # 3. GitHub'a Push
    logger.info("📤 Pushing to GitHub (Coolify will auto-deploy via App)...")
    success, output = run_command(["git", "push", "origin", "main"])
    
    if success:
        logger.info("✅ Successfully pushed! Check Coolify dashboard for build progress.")
    else:
        # Force push gerekiyorsa (sıfırlama durumlarında)
        logger.warning("⚠️ Standard push failed, attempting --force...")
        success, output = run_command(["git", "push", "origin", "main", "--force"])
        if success:
             logger.info("✅ Successfully force-pushed!")
        else:
             logger.error(f"❌ Push failed: {output}")
             return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
# Last Test: 01/09/2026 03:59:51
