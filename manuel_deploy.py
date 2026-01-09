#!/usr/bin/env python3
import sys
import os
import urllib.request
import logging

# =============================================================================
# LIFECYCLE MANUAL WEBHOOK TRIGGER
# =============================================================================
# Kullanım: python manuel-deploy.py <SERVICE_NAME>
# Örnek: python manuel-deploy.py core
# =============================================================================

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger("manual-deploy")

# UUID Listesi (Gerektiğinde güncelleyebilirsiniz)
SERVICE_UUIDS = {
    "core": "lifecycle-core",
    "web": "lifecycle-web",
    "auth": "lifecycle-auth",
    "gateway": "lifecycle-gateway",
    "notifications": "lifecycle-notifications",
    "analysis": "lifecycle-analysis",
    "executor": "lifecycle-executor",
    "trading": "lifecycle-trading",
    "market": "lifecycle-market",
    "scheduler": "lifecycle-scheduler",
    "billing": "lifecycle-billing",
    "admin": "lifecycle-admin",
    "defi": "lifecycle-defi",
    "social": "lifecycle-social",
}

COOLIFY_TOKEN = "3|YayeLHJtg5NS38R3TDV9CX1c6xQvNUQi2ILlJBrq0674cf0e"
COOLIFY_URL = os.environ.get("COOLIFY_URL", "http://212.64.201.27:8000/api/v1/deploy")

def trigger(service_name):
    token = os.environ.get("COOLIFY_TOKEN", COOLIFY_TOKEN)
    if not token:
        logger.error("❌ COOLIFY_TOKEN environment variable not set!")
        return

    uuid = SERVICE_UUIDS.get(service_name.lower())
    if not uuid:
        logger.error(f"❌ Unknown service: {service_name}. Available: {list(SERVICE_UUIDS.keys())}")
        return

    try:
        url = f"{COOLIFY_URL}?uuid={uuid}&force=true"

        req = urllib.request.Request(url, method="GET")
        req.add_header("Authorization", f"Bearer {token}")
        
        with urllib.request.urlopen(req, timeout=10) as resp:
            logger.info(f"🚀 Triggered {service_name} (HTTP {resp.status})")
    except Exception as e:
        logger.error(f"❌ Failed to trigger {service_name}: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python manuel-deploy.py <service_name>")
        sys.exit(1)
    
    trigger(sys.argv[1])
