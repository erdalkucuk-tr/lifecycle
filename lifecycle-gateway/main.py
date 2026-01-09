
from fastapi import FastAPI, Request, HTTPException, Response, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import httpx
import os
import sys
import logging

# Local Internal Imports
from internal.env import ALLOWED_ORIGINS, SERVICE_NAME, VERSION, PORT, HOST, SERVICE_REGISTRY
from internal.logger import setup_logging

# Setup logging
logger = setup_logging(SERVICE_NAME)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🌐 {SERVICE_NAME} (API Gateway) Starting... (v{VERSION})")
    # Initialize shared HTTP client
    app.state.client = httpx.AsyncClient(timeout=60.0, follow_redirects=True)
    yield
    await app.state.client.aclose()
    logger.info(f"🛑 {SERVICE_NAME} Stopping...")

app = FastAPI(title="Lifecycle API Gateway", version=VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"service": SERVICE_NAME, "version": VERSION, "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": SERVICE_NAME}

async def _proxy_request(request: Request, method: str, target_url: str, body: bytes = None):
    """Generic proxy helper"""
    client = request.app.state.client
    
    # Exclude headers that can confuse the target
    exclude_headers = {'host', 'content-length'}
    headers = {
        key: value 
        for key, value in request.headers.items() 
        if key.lower() not in exclude_headers
    }
    
    try:
        response = await client.request(
            method=method,
            url=target_url,
            headers=headers,
            content=body,
            params=request.query_params
        )
        return response
    except httpx.RequestError as exc:
        logger.error(f"Proxy connection failed to {target_url}: {exc}")
        raise HTTPException(status_code=502, detail="Bad Gateway: Target Service Unreachable")

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"])
async def api_gateway(request: Request, path: str):
    """
    Intelligent routing based on path prefix matches against SERVICE_REGISTRY.
    """
    path_segments = path.strip("/").split("/")
    if not path_segments:
         return {"message": "Lifecycle Gateway"}

    # Find matching service
    matched_service = None
    target_config = None
    
    # Strategy 1: Match by prefix (e.g. /api/v1/auth)
    current_path = f"/{path}"
    
    for svc_name, config in SERVICE_REGISTRY.items():
        prefix = config.get("prefix")
        if current_path.startswith(prefix):
             matched_service = svc_name
             target_config = config
             break
    
    # Strategy 2: Match by first segment if simplified routing (fallback)
    # e.g. /auth/... -> auth service
    if not matched_service:
         first_segment = path_segments[0]
         # Special handling for "api" prefix (e.g. /api/v1/...)
         if first_segment == "api" and len(path_segments) > 2:
             # Try matching the third segment (e.g. auth in api/v1/auth)
             service_key = path_segments[2]
             if service_key in SERVICE_REGISTRY:
                 matched_service = service_key
                 target_config = SERVICE_REGISTRY[service_key]

    if not target_config:
         # Default to CORE if no specific service matched, BUT only if it looks like an API call
         # or 404
         logger.warning(f"No route match for {path}")
         raise HTTPException(status_code=404, detail="Route not found")

    target_base = target_config["url"]
    
    # Construct target URL
    # If rewrite_path is True, we might strip the prefix. Currently defaults to False (preserve full path)
    # Most services expect /api/v1/...
    target_url = f"{target_base}/{path}"
    
    logger.info(f"Routing {request.method} {path} -> {target_url} ({matched_service})")
    
    body = await request.body()
    proxy_response = await _proxy_request(request, request.method, target_url, body)
    
    # Stream response back
    return Response(
        content=proxy_response.content,
        status_code=proxy_response.status_code,
        headers={k: v for k, v in proxy_response.headers.items() if k.lower() != 'transfer-encoding'}
    )

if __name__ == "__main__":
    import uvicorn
    # Use config port or env override
    port = int(os.environ.get("PORT", PORT))
    uvicorn.run(app, host=HOST, port=port)