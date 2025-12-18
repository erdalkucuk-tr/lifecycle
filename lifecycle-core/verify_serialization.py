
import asyncio
import websockets
import json
import time

async def verify_serialization():
    uri = "ws://localhost:8000/ws/v1"
    
    print(f"Connecting to {uri}...")
    async with websockets.connect(uri) as websocket:
        print("Connected!")
        
        # 1. Send GET_STATE
        print("Sending GET_STATE...")
        req_id = "test_state_1"
        await websocket.send(json.dumps({
            "type": "GET_STATE",
            "requestId": req_id,
            "data": {}
        }))
        
        # 2. Wait for response
        timeout = 10
        start_wait = time.time()
        
        while time.time() - start_wait < timeout:
            try:
                msg = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                data = json.loads(msg)
                
                if data.get("requestId") == req_id:
                    print("✅ GET_STATE response received")
                    if data.get("success"):
                        print("✅ Success: True")
                        # Check some fields
                        res_data = data.get("data", {})
                        print(f"   Balance: {res_data.get('balance')}")
                        print(f"   Positions: {len(res_data.get('positions', []))}")
                        print(f"   Orders: {len(res_data.get('orders', []))}")
                        print(f"   TradeHistory: {len(res_data.get('tradeHistory', []))}")
                        print("\nSUCCESS: Serialization fix verified!")
                    else:
                        print(f"❌ Error: {data.get('error')}")
                    return
                    
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                print(f"Error: {e}")
                break
                
        print("\nFAILURE: Timeout waiting for GET_STATE response.")

if __name__ == "__main__":
    asyncio.run(verify_serialization())
