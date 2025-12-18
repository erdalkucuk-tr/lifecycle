import asyncio
import websockets
import json
import requests
import time

# Configuration
BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/ws/v1"
EMAIL = "superadmin@lifecycle.tr"
PASSWORD = "lifecycle2024!"

async def check_state_only():
    # 1. Login
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})
    token = resp.json()["access_token"]

    # 2. Connect
    uri = f"{WS_URL}?token={token}"
    async with websockets.connect(uri) as websocket:
        # Get State
        get_state_req = {
            "type": "GET_STATE",
            "requestId": "check_persistence",
            "data": {}
        }
        await websocket.send(json.dumps(get_state_req))
        print("Sent GET_STATE.")
        
        while True:
            msg = await websocket.recv()
            data = json.loads(msg)
            if data.get("requestId") == "check_persistence":
                snapshot = data.get("data", {})
                print(f"Snapshot Bot Running: {snapshot.get('bot_running')}")
                break
            if data.get("type") == "STATE_SNAPSHOT":
                 # Handle cases where type is lifted to top level
                 snapshot = data.get("data", {})
                 print(f"Snapshot Bot Running (from type): {snapshot.get('bot_running')}")
                 break

if __name__ == "__main__":
    asyncio.run(check_state_only())
