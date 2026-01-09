
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
import sys
import logging

# internal imports
sys.path.insert(0, os.path.dirname(__file__))

from internal.config.central_config import ALLOWED_ORIGINS
from internal.utils.logging_config import setup_logging
from services.scheduler_service import get_scheduler_service
from jobs.system_jobs import check_system_health, cleanup_temp_files
from routers import scheduler

logger = setup_logging("lifecycle-scheduler")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("⏳ Lifecycle Scheduler Service Starting...")
    
    # Initialize and Start Scheduler
    service = get_scheduler_service()
    service.start()
    
    # Register Default Jobs
    # Note: In production, we might load these from DB or check if they exist to avoid duplicates
    try:
        if not service.get_job("job_system_health"):
            service.add_job(
                check_system_health, 
                'interval', 
                minutes=5, 
                id="job_system_health", 
                replace_existing=True
            )
        
        if not service.get_job("job_cleanup"):
            service.add_job(
                cleanup_temp_files, 
                'cron', 
                hour=3, 
                minute=0, 
                id="job_cleanup", 
                replace_existing=True
            )
            
        logger.info("✅ Default jobs registered")
    except Exception as e:
        logger.error(f"Failed to register default jobs: {e}")

    yield
    
    service.shutdown()
    logger.info("🛑 Lifecycle Scheduler Service Stopping...")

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
    service = get_scheduler_service()
    running = service.scheduler.running
    return {"status": "healthy" if running else "unhealthy", "service": "scheduler", "scheduler_running": running}

# Include Routers
app.include_router(scheduler.router)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8017))
    uvicorn.run(app, host="0.0.0.0", port=port)