from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import sys
import os

# Ensure local imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from services.scheduler_service import get_scheduler_service

router = APIRouter(prefix="/api/v1/scheduler", tags=["Scheduler"])

class JobResponse(BaseModel):
    id: str
    name: str
    next_run_time: Optional[str] = None
    trigger: str

@router.get("/jobs", response_model=List[JobResponse])
async def list_jobs():
    """List all active jobs."""
    service = get_scheduler_service()
    return service.get_jobs()

@router.post("/jobs/{job_id}/trigger")
async def trigger_job(job_id: str):
    """Manually trigger a job immediately (one-off)."""
    service = get_scheduler_service()
    success = service.trigger_job(job_id)
    if not success:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"status": "triggered", "job_id": job_id}

@router.delete("/jobs/{job_id}")
async def remove_job(job_id: str):
    """Remove a job."""
    service = get_scheduler_service()
    try:
        service.scheduler.remove_job(job_id)
        return {"status": "removed", "job_id": job_id}
    except Exception:
        raise HTTPException(status_code=404, detail="Job not found")
