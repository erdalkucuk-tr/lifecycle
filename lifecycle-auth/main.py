
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
import sys

# Local Internal Imports
from internal.env import ALLOWED_ORIGINS, SERVICE_NAME, VERSION, PORT, HOST
from internal.logger import setup_logging

# Setup logging
logger = setup_logging(SERVICE_NAME)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🔐 {SERVICE_NAME} Service Starting... (v{VERSION})")
    yield
    logger.info(f"🛑 {SERVICE_NAME} Service Stopping...")

app = FastAPI(title=f"Lifecycle {SERVICE_NAME.capitalize()} Service", version=VERSION, lifespan=lifespan)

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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)