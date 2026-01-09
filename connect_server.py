#!/usr/bin/env python3
import paramiko
import sys
import time
import logging

# =============================================================================
# LIFECYCLE SOVEREIGN CONNECT v2.0 - Unified Server Portal
# =============================================================================
# Host: 212.64.201.27 | User: erdal | Root Access: Auto-Sudo
# Coolify API Integration Included
# =============================================================================

logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger("connect-server")

# Server Configuration
SERVER_HOST = "212.64.201.27"
SERVER_USER = "erdal"
SERVER_PASSWORD = "Hamza1976H?."

# Coolify Configuration
COOLIFY_URL = "http://212.64.201.27:8000"
COOLIFY_TOKEN = "3|YayeLHJtg5NS38R3TDV9CX1c6xQvNUQi2ILlJBrq0674cf0e"

def execute_remote_sudo(command: str, timeout: int = 30) -> tuple:
    """Execute a command on the remote server with sudo privileges."""
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(SERVER_HOST, username=SERVER_USER, password=SERVER_PASSWORD, timeout=15)
        
        # PTY required for sudo interaction
        stdin, stdout, stderr = client.exec_command(f"sudo -S {command}", get_pty=True, timeout=timeout)
        
        # Immediate password feed for sudo
        time.sleep(0.5)
        stdin.write(SERVER_PASSWORD + '\n')
        stdin.flush()
        
        out = stdout.read().decode('utf-8', errors='ignore')
        err = stderr.read().decode('utf-8', errors='ignore')
        
        client.close()
        return out, err
    except Exception as e:
        return "", f"Connection failed: {str(e)}"

def execute_remote(command: str, timeout: int = 30) -> tuple:
    """Execute a command on the remote server without sudo."""
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(SERVER_HOST, username=SERVER_USER, password=SERVER_PASSWORD, timeout=15)
        
        stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
        
        out = stdout.read().decode('utf-8', errors='ignore')
        err = stderr.read().decode('utf-8', errors='ignore')
        
        client.close()
        return out, err
    except Exception as e:
        return "", f"Connection failed: {str(e)}"

def get_docker_status() -> str:
    """Get status of all Docker containers."""
    out, _ = execute_remote_sudo("docker ps --format 'table {{.Names}}\t{{.Status}}'")
    return out

def get_docker_logs(container: str, lines: int = 50) -> str:
    """Get logs from a specific Docker container."""
    out, _ = execute_remote_sudo(f"docker logs {container} --tail {lines}")
    return out

def restart_container(container: str) -> str:
    """Restart a Docker container."""
    out, _ = execute_remote_sudo(f"docker restart {container}")
    return out

def get_coolify_headers() -> dict:
    """Get headers for Coolify API requests."""
    return {"Authorization": f"Bearer {COOLIFY_TOKEN}"}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python connect_server.py '<command>'")
        print("Examples:")
        print("  python connect_server.py 'docker ps'")
        print("  python connect_server.py 'docker logs lifecycle-core --tail 50'")
        sys.exit(1)
    
    command = " ".join(sys.argv[1:])
    output, error = execute_remote_sudo(command)
    
    if output:
        # Clean the sudo prompt from output
        clean_lines = [l for l in output.splitlines() if "[sudo] password for erdal:" not in l]
        print("\n".join(clean_lines))
    
    if error and "sudo" not in error.lower() and len(error.strip()) > 0:
        print(f"❌ Error: {error}", file=sys.stderr)
