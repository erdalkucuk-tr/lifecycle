# API Documentation - Enhanced Swagger/OpenAPI

## Overview
Comprehensive API documentation with examples, authentication guide, and Postman collection.

## FastAPI Automatic Documentation

### 1. Enhanced Metadata
```python
# main.py
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI(
    title="Lifecycle Scalping AI API",
    description="""
    ## Private SaaS Trading Platform API
    
    Advanced AI-powered trading bot with comprehensive market analysis.
    
    ### Features
    * 🤖 Autonomous trading with AI decision-making
    * 📊 Real-time market analysis
    * 🔐 Secure authentication with JWT
    * 💰 Spot & Futures trading support
    * 📈 Paper trading simulation
    
    ### Authentication
    All protected endpoints require a Bearer token in the Authorization header:
    ```
    Authorization: Bearer <your_jwt_token>
    ```
    
    Get your token by calling `/api/v1/auth/login` with your credentials.
    
    ### Rate Limiting
    API requests are limited to 60 requests per minute per IP address.
    """,
    version="2.0.0",
    contact={
        "name": "Lifecycle Support",
        "email": "support@lifecycle.tr",
        "url": "https://lifecycle.tr"
    },
    license_info={
        "name": "Proprietary",
        "url": "https://lifecycle.tr/license"
    }
)

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    # Add security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }
    
    # Add tags
    openapi_schema["tags"] = [
        {
            "name": "Authentication",
            "description": "User authentication and authorization"
        },
        {
            "name": "Trading",
            "description": "Trading operations (Spot & Futures)"
        },
        {
            "name": "Analysis",
            "description": "Market analysis and AI signals"
        },
        {
            "name": "Admin",
            "description": "Administrative operations (Super Admin only)"
        }
    ]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
```

### 2. Enhanced Endpoint Documentation
```python
@router.post(
    "/login",
    response_model=Token,
    summary="User Login",
    description="""
    Authenticate user and receive JWT token.
    
    The token expires in 1 hour and must be included in the Authorization header
    for all protected endpoints.
    
    **Example:**
    ```json
    {
        "email": "user@example.com",
        "password": "securepassword123"
    }
    ```
    """,
    responses={
        200: {
            "description": "Successful login",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "token_type": "bearer",
                        "expires_in": 3600
                    }
                }
            }
        },
        401: {
            "description": "Invalid credentials",
            "content": {
                "application/json": {
                    "example": {"detail": "Invalid email or password"}
                }
            }
        },
        403: {
            "description": "Account not approved",
            "content": {
                "application/json": {
                    "example": {"detail": "Account pending approval"}
                }
            }
        }
    },
    tags=["Authentication"]
)
async def login(credentials: UserLogin):
    # Implementation
    pass
```

## Postman Collection

### 1. Generate Collection
```python
# scripts/generate_postman_collection.py
import json
from main import app

def generate_postman_collection():
    """Generate Postman collection from OpenAPI schema"""
    openapi = app.openapi()
    
    collection = {
        "info": {
            "name": "Lifecycle Scalping AI",
            "description": openapi["info"]["description"],
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
        },
        "auth": {
            "type": "bearer",
            "bearer": [
                {
                    "key": "token",
                    "value": "{{jwt_token}}",
                    "type": "string"
                }
            ]
        },
        "variable": [
            {
                "key": "base_url",
                "value": "http://localhost:8000",
                "type": "string"
            },
            {
                "key": "jwt_token",
                "value": "",
                "type": "string"
            }
        ],
        "item": []
    }
    
    # Convert OpenAPI paths to Postman requests
    for path, methods in openapi["paths"].items():
        for method, details in methods.items():
            request = {
                "name": details.get("summary", path),
                "request": {
                    "method": method.upper(),
                    "header": [],
                    "url": {
                        "raw": "{{base_url}}" + path,
                        "host": ["{{base_url}}"],
                        "path": path.split("/")[1:]
                    }
                }
            }
            
            if "requestBody" in details:
                request["request"]["body"] = {
                    "mode": "raw",
                    "raw": json.dumps(
                        details["requestBody"]["content"]["application/json"].get("example", {}),
                        indent=2
                    ),
                    "options": {
                        "raw": {
                            "language": "json"
                        }
                    }
                }
            
            collection["item"].append(request)
    
    with open("postman_collection.json", "w") as f:
        json.dump(collection, f, indent=2)
    
    print("✅ Postman collection generated: postman_collection.json")

if __name__ == "__main__":
    generate_postman_collection()
```

### 2. Environment Variables
```json
{
  "name": "Lifecycle - Production",
  "values": [
    {
      "key": "base_url",
      "value": "https://api.lifecycle.tr",
      "enabled": true
    },
    {
      "key": "jwt_token",
      "value": "",
      "enabled": true
    }
  ]
}
```

## Interactive Documentation

### Access Points
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### Custom Docs Page
```html
<!-- static/api-docs.html -->
<!DOCTYPE html>
<html>
<head>
    <title>Lifecycle API Documentation</title>
    <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@4/swagger-ui.css">
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://unpkg.com/swagger-ui-dist@4/swagger-ui-bundle.js"></script>
    <script>
        SwaggerUIBundle({
            url: '/openapi.json',
            dom_id: '#swagger-ui',
            deepLinking: true,
            presets: [
                SwaggerUIBundle.presets.apis,
                SwaggerUIBundle.SwaggerUIStandalonePreset
            ],
            plugins: [
                SwaggerUIBundle.plugins.DownloadUrl
            ],
            layout: "StandaloneLayout"
        });
    </script>
</body>
</html>
```

## Code Examples

### Python
```python
import requests

# Login
response = requests.post(
    "http://localhost:8000/api/v1/auth/login",
    json={"email": "user@example.com", "password": "password"}
)
token = response.json()["access_token"]

# Get user info
headers = {"Authorization": f"Bearer {token}"}
user_info = requests.get(
    "http://localhost:8000/api/v1/auth/me",
    headers=headers
).json()
```

### JavaScript
```javascript
// Login
const response = await fetch('http://localhost:8000/api/v1/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        email: 'user@example.com',
        password: 'password'
    })
});
const { access_token } = await response.json();

// Get user info
const userInfo = await fetch('http://localhost:8000/api/v1/auth/me', {
    headers: { 'Authorization': `Bearer ${access_token}` }
}).then(res => res.json());
```

### cURL
```bash
# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password"}'

# Get user info
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <your_token>"
```

## Status: ✅ ALREADY IMPLEMENTED
FastAPI provides automatic Swagger/ReDoc documentation.
Only need to enhance with:
1. Better descriptions
2. Example responses
3. Postman collection generation
