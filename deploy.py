#!/usr/bin/env python3
import sys
import os
import subprocess
import logging
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

# =============================================================================
# LIFECYCLE STANDALONE DEPLOYER v2.0
# =============================================================================
# Bu script tamamen bağımsızdır. Hiçbir dış klasöre (shared vb.) ihtiyaç duymaz.
# Tüm derleme ve dağıtım süreçlerini sunucu (Coolify) üzerinden yönetir.
# =============================================================================

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("deploy")

# Project Root
PROJECT_ROOT = Path(__file__).parent.absolute()
os.chdir(PROJECT_ROOT)

# =============================================================================
# CONFIGURATION (Coolify Webhook UUIDs)
# =============================================================================
# Bu değerleri Coolify panelinden aldığınız UUID'ler ile güncelleyebilirsiniz.
# Eğer ortam değişkeni (Environment Variable) varsa onları öncelikli kullanır.
COOLIFY_API_BASE = os.environ.get("COOLIFY_URL", "https://app.coolify.io/api/v1/deploy")
COOLIFY_TOKEN = os.environ.get("COOLIFY_TOKEN", "")

SERVICE_UUIDS = {
    "auth": os.environ.get("COOLIFY_AUTH_UUID", "kkscc4cs0ok44soosc88oksg"),
    "gateway": os.environ.get("COOLIFY_GATEWAY_UUID", "gogkk0scoc08ccswcw8wkwoo"),
    "web": os.environ.get("COOLIFY_WEB_UUID", "owswwcswkccoc4ocokcsw0wc"),
    "core": os.environ.get("COOLIFY_CORE_UUID", "wc4c0gcocggwcogc0wk8occ0"),
    "notifications": os.environ.get("COOLIFY_NOTIFICATIONS_UUID", "wcgs0sw8kc0k8ogosokck0cw"),
    "trading": os.environ.get("COOLIFY_TRADING_UUID", ""),
    "market": os.environ.get("COOLIFY_MARKET_UUID", ""),
    "analysis": os.environ.get("COOLIFY_ANALYSIS_UUID", "kcgcwgkogk0ksocwscogccwg"),
    "executor": os.environ.get("COOLIFY_EXECUTOR_UUID", "wcskgs8skkskcwskww808g4w"),
    "billing": os.environ.get("COOLIFY_BILLING_UUID", ""),
    "admin": os.environ.get("COOLIFY_ADMIN_UUID", ""),
    "defi": os.environ.get("COOLIFY_DEFI_UUID", ""),
    "social": os.environ.get("COOLIFY_SOCIAL_UUID", ""),
    "scheduler": os.environ.get("COOLIFY_SCHEDULER_UUID", ""),
}

def run_command(cmd: list) -> tuple:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)

def analyze_changes():
    """Hangi servislerin değiştiğini analiz et"""
    changes = {k: False for k in SERVICE_UUIDS.keys()}
    
    # Git üzerinden değişen dosyaları al
    success, output = run_command(["git", "diff", "--name-only", "HEAD~1", "HEAD"])
    if not success:
        success, output = run_command(["git", "diff", "--name-only"]) # Uncommitted changes
        
    changed_files = output.splitlines()
    
    for f in changed_files:
        # Mikroservis dizin yapısını kontrol et (lifecycle-*)
        for service in SERVICE_UUIDS.keys():
            if f.startswith(f"lifecycle-{service}/"):
                changes[service] = True
                
    return changes

def trigger_coolify(name, uuid, force=False):
    """Coolify Webhook tetikle"""
    if not COOLIFY_TOKEN or not uuid:
        return False
        
    try:
        force_param = "true" if force else "false"
        url = f"{COOLIFY_API_BASE}?uuid={uuid}&force={force_param}"
        req = urllib.request.Request(url, method="GET")
        req.add_header("Authorization", f"Bearer {COOLIFY_TOKEN}")
        
        with urllib.request.urlopen(req, timeout=30) as resp:
            logger.info(f"   [OK] {name} deployment triggered (HTTP {resp.status})")
            return True
    except Exception as e:
        logger.error(f"   [ERROR] {name}: {e}")
        return False

def main():
    logger.info("🚀 Lifecycle Standalone Deployer starting...")
    
    # 1. Git Add & Commit
    commit_msg = f"deploy: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        commit_msg = sys.argv[1]

    logger.info(f"📝 Committing changes: {commit_msg}")
    run_command(["git", "add", "."])
    run_command(["git", "commit", "-m", commit_msg])

    # 2. Push to GitHub
    logger.info("📤 Pushing to GitHub...")
    success, output = run_command(["git", "push", "origin", "main"])
    if not success:
        logger.error(f"❌ Git push failed: {output}")
        return 1
    
    # 3. Analyze and Trigger
    logger.info("🔍 Analyzing service changes...")
    changes = analyze_changes()
    
    # Eğer --force varsa veya hiç değişiklik bulunamadıysa (ilk deploy vb.) her şeyi tetikle
    force_all = "--force" in sys.argv
    triggered = 0
    
    for service, has_changed in changes.items():
        if has_changed or force_all:
            uuid = SERVICE_UUIDS.get(service)
            if uuid:
                if trigger_coolify(service.capitalize(), uuid, force=force_all):
                    triggered += 1

    if triggered == 0:
        logger.info("ℹ️ No service changes detected. Nothing to deploy.")
    else:
        logger.info(f"✨ Successfully triggered {triggered} services.")

    logger.info("✅ Deployment process finished.")
    return 0

if __name__ == "__main__":
    sys.exit(main())