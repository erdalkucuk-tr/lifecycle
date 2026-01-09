
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import httpx
import os
import sys

# Local Internal Imports
from internal.env import ALLOWED_ORIGINS, SERVICE_NAME, VERSION, PORT, HOST, SERVICE_REGISTRY
from internal.logger import setup_logging

# Setup logging
logger = setup_logging(SERVICE_NAME)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🌐 {SERVICE_NAME} (API Gateway) Starting... (v{VERSION})")
    yield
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

# Dynamic Proxying Logic
@app.api_route("/{service_path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy(request: Request, service_path: str):
    # Determine target service from path
    target_service = None
    path_segments = service_path.split("/")
    
    # Simple routing logic
    if "auth" in path_segments:
        target_service = SERVICE_REGISTRY["auth"]
    elif "notifications" in path_segments:
        target_service = SERVICE_REGISTRY["notifications"]
    else:
        target_service = SERVICE_REGISTRY["core"]

    url = f"{target_service['url']}/{service_path}"
    
    async with httpx.AsyncClient() as client:
        # Forward request to local service
        # (Real implementation would include auth headers, error handling etc.)
        proxy_res = await client.request(
            method=request.method,
            url=url,
            headers=request.headers.items(),
            content=await request.body()
        )
        return proxy_res.content

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)