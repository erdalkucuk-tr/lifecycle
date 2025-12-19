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

async def start_bot_only():
    # 1. Login
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})
    token = resp.json()["access_token"]

    # 2. Connect
    uri = f"{WS_URL}?token={token}"
    async with websockets.connect(uri) as websocket:
        # Start Bot
        start_req = {
            "type": "START_BOT",
            "requestId": "start_only",
            "data": {"market_type": "SPOT"}
        }
        await websocket.send(json.dumps(start_req))
        print("Sent START_BOT.")
        
        while True:
            msg = await websocket.recv()
            data = json.loads(msg)
            if data.get("requestId") == "start_only":
                print(f"Start Response: {data}")
                break

if __name__ == "__main__":
    asyncio.run(start_bot_only())
