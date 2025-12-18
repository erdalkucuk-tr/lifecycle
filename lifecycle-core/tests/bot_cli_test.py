import asyncio
import websockets
import json
import requests
import time
import sys

# Configuration
BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/ws/v1"
EMAIL = "superadmin@lifecycle.tr"
PASSWORD = "lifecycle2024!"

async def run_bot_test():
    # 1. Login
    print(f"Logging in as {EMAIL}...")
    try:
        resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "email": EMAIL,
            "password": PASSWORD
        })
        resp.raise_for_status()
        token = resp.json()["access_token"]
        print("Login successful.")
    except Exception as e:
        print(f"Login failed: {e}")
        return

    # 2. Connect
    uri = f"{WS_URL}?token={token}"
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected to WS.")
            
            # Start Bot
            start_req = {
                "type": "START_BOT",
                "requestId": "start_" + str(int(time.time())),
                "data": {"market_type": "SPOT"}
            }
            await websocket.send(json.dumps(start_req))
            print("Sent START_BOT.")
            
            # Wait for response
            while True:
                msg = await websocket.recv()
                data = json.loads(msg)
                if data.get("requestId") == start_req["requestId"]:
                    print(f"Start Response: {data}")
                    break
                if data.get("type") == "STATE_SNAPSHOT":
                    print("Received Initial Snapshot.")
            
            # Wait 2 seconds
            print("Waiting 2s...")
            await asyncio.sleep(2)
            
            # Get State (Simulate Page Refresh)
            get_state_req = {
                "type": "GET_STATE",
                "requestId": "refresh_" + str(int(time.time())),
                "data": {}
            }
            await websocket.send(json.dumps(get_state_req))
            print("Sent GET_STATE.")
            
            while True:
                msg = await websocket.recv()
                data = json.loads(msg)
                if data.get("requestId") == get_state_req["requestId"]:
                    snapshot = data.get("data", {})
                    print(f"Snapshot Bot Running: {snapshot.get('bot_running')}")
                    if snapshot.get("bot_running") is True:
                        print("✅ Bot is STILL RUNNING after 'refresh'")
                    else:
                        print("❌ Bot RESET to STOPPED after 'refresh'")
                    break
            
            # Stop Bot
            stop_req = {
                "type": "STOP_BOT",
                "requestId": "stop_" + str(int(time.time())),
                "data": {}
            }
            await websocket.send(json.dumps(stop_req))
            print("Sent STOP_BOT.")
            
            while True:
                msg = await websocket.recv()
                data = json.loads(msg)
                if data.get("requestId") == stop_req["requestId"]:
                    print(f"Stop Response: {data}")
                    break

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(run_bot_test())
