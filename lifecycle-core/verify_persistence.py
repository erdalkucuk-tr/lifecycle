
import httpx
import asyncio
import time
import sys
import os

BASE_URL = "http://localhost:8000/api/v1"

async def verify():
    print("[START] Starting Persistence Verification...")
    
    async with httpx.AsyncClient() as client:
        # 1. Login as SuperAdmin (Should be auto-seeded)
        print("\n[1] Testing SuperAdmin Login (Auto-Seeded)...")
        try:
            resp = await client.post(f"{BASE_URL}/auth/login", json={
                "email": "superadmin@lifecycle.tr",
                "password": "lifecycle2024!"
            }, timeout=10)
            
            if resp.status_code == 200:
                print(" -> SuperAdmin Login Success!")
                token = resp.json()["access_token"]
                # Verify /me
                me_resp = await client.get(f"{BASE_URL}/auth/me", headers={"Authorization": f"Bearer {token}"})
                print(f" -> /me: {me_resp.status_code} {me_resp.json().get('email')}")
                
                 # 1.1 Verify Admin Endpoints
                print("\n[1.1] Verify Admin Endpoints...")
                admin_users = await client.get(f"{BASE_URL}/admin/users", headers={"Authorization": f"Bearer {token}"})
                print(f" -> /admin/users: {admin_users.status_code} Count: {len(admin_users.json()) if admin_users.status_code==200 else 'Error'}")

                pending_users = await client.get(f"{BASE_URL}/superadmin/pending-users", headers={"Authorization": f"Bearer {token}"})
                print(f" -> /superadmin/pending-users: {pending_users.status_code} Count: {len(pending_users.json()) if pending_users.status_code==200 else 'Error'}")
            else:
                print(f" -> SuperAdmin Login Failed: {resp.status_code} {resp.text}")
                # return # Continue to test registration
        except Exception as e:
            print(f" -> Connection Error: {e}")
            # return # Continue

        # 2. Register Test User
        timestamp = int(time.time())
        test_email = f"persist_{timestamp}@example.com"
        print(f"\n[2] Registering Test User: {test_email}...")
        
        reg_data = {
            "email": test_email,
            "password": "securepassword123", # >8 chars
            "name": "Persistence Test User",
            "binance_id": "12345",
            # Profile fields might be required depending on schema, let's add them
            "portfolio_size": "0-1k",
            "trading_experience": "beginner",
            "application_reason": "Testing persistence",
            "referred_by": ""
        }
        
        reg_resp = await client.post(f"{BASE_URL}/auth/register", json=reg_data)
        if reg_resp.status_code == 200:
            print(f" -> Registration Success! ID: {reg_resp.json().get('id')}")
        else:
            print(f" -> Registration Failed: {reg_resp.status_code} {reg_resp.text}")
            return

        # 3. Login as Test User (Check Immediate)
        print("\n[3] Testing Immediate Login (Test User)...")
        login_resp = await client.post(f"{BASE_URL}/auth/login", json={
            "email": test_email,
            "password": "securepassword123"
        })
        
        # Note: New users might need approval (HTTP 403)
        if login_resp.status_code == 200:
            print(" -> Login Success (Auto-Approved?)")
        elif login_resp.status_code == 403:
            print(" -> Login Failed as Expected (403 Forbidden - Needs Approval)")
            print(" -> User exists but is not active/approved. This confirms persistence of 'created' state.")
        elif login_resp.status_code == 401:
            print(f" -> Login Failed (401 Unauthorized) - Credentials rejected?")
        else:
             print(f" -> Unexpected Login Status: {login_resp.status_code} {login_resp.text}")

        # Write email to a temp file for the next step check
        with open("last_test_email.txt", "w") as f:
            f.write(test_email)
            
        print("\n[DONE] Verification Part 1 Complete. Ready for Restart.")

if __name__ == "__main__":
    asyncio.run(verify())
