from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
"""

from dotenv import load_dotenv
load_dotenv()

LIFECYCLE SOCIAL - Social Trading Service
Port: 8016
Handles: Social feeds, Leaderboards, Following, Trader profiles
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.config import ALLOWED_ORIGINS
from shared.utils.logging_config import setup_logging
logger = setup_logging("lifecycle-social")
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("👥 Lifecycle Social Service Starting...")
    yield
    logger.info("🛑 Lifecycle Social Service Stopping...")
app = FastAPI(title="Lifecycle Social Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
async def root():
    return {"service": "lifecycle-social", "version": "1.0.0", "status": "running"}
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "social"}
# TODO: Import routers from lifecycle-core
# from routers import social_feed, leaderboards, following, trader_profiles
# app.include_router(social_feed.router, prefix="/api/v1/social/feed")
# app.include_router(leaderboards.router, prefix="/api/v1/social/leaderboards")
# app.include_router(following.router, prefix="/api/v1/social/following")
# app.include_router(trader_profiles.router, prefix="/api/v1/social/profiles")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8016)  # nosec B104