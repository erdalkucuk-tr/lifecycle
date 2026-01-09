import os
import re
import yaml

PROJECT_ROOT = r"d:\lifecycle"

SERVICES = [
    "lifecycle-admin",
    "lifecycle-analysis",
    "lifecycle-auth",
    "lifecycle-billing",
    "lifecycle-core",
    "lifecycle-defi",
    "lifecycle-executor",
    "lifecycle-gateway",
    "lifecycle-market",
    "lifecycle-notifications",
    "lifecycle-scheduler",
    "lifecycle-social",
    "lifecycle-trading",
    "lifecycle-web"
]

def get_docker_port(path):
    dockerfile = os.path.join(path, "Dockerfile")
    if not os.path.exists(dockerfile):
        return None
    with open(dockerfile, "r") as f:
        content = f.read()
        match = re.search(r"EXPOSE\s+(\d+)", content)
        return int(match.group(1)) if match else None

def get_main_port(path):
    main_py = os.path.join(path, "main.py")
    if not os.path.exists(main_py):
        return None
    with open(main_py, "r", encoding="utf-8") as f:
        content = f.read()
        # Look for port=80XX or PORT definition
        # Explicit uvicorn run
        match = re.search(r"port\s*=\s*(\d{4})", content)
        if match: 
            return int(match.group(1))
        
        # Env get default
        match = re.search(r'os\.environ\.get\("PORT",\s*(\d{4})\)', content)
        if match:
            return int(match.group(1))
            
        # Hardcoded variable assignment like PORT = 8012
        match = re.search(r"PORT\s*=\s*(\d{4})", content)
        if match:
            return int(match.group(1))
            
    return None

def check_requirements(path):
    req_file = os.path.join(path, "requirements.txt")
    if not os.path.exists(req_file):
        return "MISSING"
    with open(req_file, "r", encoding="utf-8") as f:
        content = f.read().lower()
        missing = []
        if "fastapi" not in content: missing.append("fastapi")
        if "uvicorn" not in content: missing.append("uvicorn")
        return missing if missing else "OK"

print(f"{'SERVICE':<25} {'DOCKER':<10} {'MAIN.PY':<10} {'DEPS':<15}")
print("="*60)

for service in SERVICES:
    path = os.path.join(PROJECT_ROOT, service)
    if not os.path.isdir(path):
        print(f"{service:<25} NOT FOUND")
        continue

    docker_port = get_docker_port(path)
    main_port = get_main_port(path)
    if service == "lifecycle-web":
         # NextJS usually 3000, checking main.py might fail or return None
         main_port = 3000 if main_port is None else main_port 
         deps = "N/A (Node)"
    else:
        deps = str(check_requirements(path))

    print(f"{service:<25} {str(docker_port):<10} {str(main_port):<10} {deps:<15}")

print("\nChecking docker-compose.yml consistency...")
compose_path = os.path.join(PROJECT_ROOT, "docker-compose.yml")
if os.path.exists(compose_path):
    with open(compose_path, 'r') as f:
        try:
            data = yaml.safe_load(f)
            services = data.get('services', {})
            for name, svc in services.items():
                if 'ports' in svc:
                    print(f"  - {name}: {svc['ports']}")
                elif 'expose' in svc:
                     print(f"  - {name}: {svc['expose']} (Exposed internally)")
        except Exception as e:
            print(f"Error parsing compose: {e}")
else:
    print("docker-compose.yml MISSING")
