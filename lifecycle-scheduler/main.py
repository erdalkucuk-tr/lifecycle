from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
"""

from dotenv import load_dotenv
load_dotenv()

LIFECYCLE SCHEDULER - Background Jobs Service
Port: 8017
Handles: Cron jobs, Scheduled tasks, Background workers, Queue processing
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.config import ALLOWED_ORIGINS
from shared.utils.logging_config import setup_logging
logger = setup_logging("lifecycle-scheduler")
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Scheduler Service Starting...")
    yield
    logger.info("Scheduler Service Stopping...")
app = FastAPI(title="Lifecycle Scheduler Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
async def root():
    return {"service": "lifecycle-scheduler", "version": "1.0.0", "status": "running"}
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "scheduler"}
@app.get("/jobs")
async def list_jobs():
    """List all scheduled jobs"""
    return {"jobs": []}
@app.post("/jobs/{job_id}/trigger")
async def trigger_job(job_id: str):
    """Manually trigger a job"""
    return {"status": "triggered", "job_id": job_id}
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8017)  # nosec B104