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
    "core": "wc4c0gcocggwcogc0wk8occ0",
    "web": "owswwcswkccoc4ocokcsw0wc",
    "auth": "kkscc4cs0ok44soosc88oksg",
    "gateway": "gogkk0scoc08ccswcw8wkwoo",
    "notifications": "wcgs0sw8kc0k8ogosokck0cw",
    "analysis": "kcgcwgkogk0ksocwscogccwg",
    "executor": "wcskgs8skkskcwskww808g4w",
}

COOLIFY_TOKEN = "3|YayeLHJtg5NS38R3TDV9CX1c6xQvNUQi2ILlJBrq0674cf0e"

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
        url = f"https://app.coolify.io/api/v1/deploy?uuid={uuid}"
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
