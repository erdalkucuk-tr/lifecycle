import paramiko
import sys
import time
import logging

# =============================================================================
# LIFECYCLE SOVEREIGN CONNECT - Unified Server Portal v1.0
# =============================================================================
# Host: 212.64.201.27 | User: erdal | Root Access: Auto-Sudo
# =============================================================================

logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger("connect-server")

def execute_remote_sudo(command):
    host = "212.64.201.27"
    user = "erdal"
    pwd = "Hamza1976H?"
    
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(host, username=user, password=pwd, timeout=15)
        
        # PTY required for sudo interaction
        stdin, stdout, stderr = client.exec_command(f"sudo -S {command}", get_pty=True)
        
        # Immediate password feed for sudo
        time.sleep(0.5)
        stdin.write(pwd + '\n')
        stdin.flush()
        
        out = stdout.read().decode('utf-8', errors='ignore')
        err = stderr.read().decode('utf-8', errors='ignore')
        
        client.close()
        return out, err
    except Exception as e:
        return "", f"Connection failed: {str(e)}"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python connect_server.py '<command>'")
        sys.exit(1)
    
    command = " ".join(sys.argv[1:])
    output, error = execute_remote_sudo(command)
    
    if output:
        # Clean the sudo prompt from output
        clean_lines = [l for l in output.splitlines() if "[sudo] password for erdal:" not in l]
        print("\n".join(clean_lines))
    
    if error and "sudo" not in error.lower() and len(error.strip()) > 0:
        print(f"❌ Error: {error}", file=sys.stderr)
