import requests
import json
import sys

# Try standard port 8000
url = "http://localhost:8000/api/v1/auth/login"
payload = {
    "email": "superadmin@lifecycle.tr",
    "password": "lifecycle2024!"
}
headers = {
    "Content-Type": "application/json"
}

print(f"Testing Login against {url}...")
print(f"Payload: {payload}")

try:
    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response Body: {response.text}")
    
    if response.status_code == 200:
        print("✅ SUCCESS: Login working!")
    else:
        print("❌ FAILED: Login returned error.")
        
except Exception as e:
    print(f"❌ ERROR: Connection failed: {e}")
