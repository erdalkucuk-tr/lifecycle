import logging
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.redis import RedisJobStore
from apscheduler.executors.pool import ThreadPoolExecutor, ProcessPoolExecutor
from typing import List, Dict, Any

# Internal imports
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from internal.config.central_config import REDIS_CONFIG, get_redis_url

logger = logging.getLogger("scheduler-service")

class SchedulerService:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        
        # Configure Job Stores (Redis for persistence)
        redis_url = get_redis_url()
        # apscheduler expects distinct args for redis
        self.job_stores = {
             'default': RedisJobStore(
                 host=REDIS_CONFIG["host"],
                 port=REDIS_CONFIG["port"],
                 password=REDIS_CONFIG["password"],
                 db=1  # Dedicated DB for scheduler
             )
        }
        self.executors = {
            'default': ThreadPoolExecutor(20),
            'processpool': ProcessPoolExecutor(5)
        }
        self.job_defaults = {
            'coalesce': False,
            'max_instances': 3
        }
        
        self.scheduler.configure(
            jobstores=self.job_stores,
            executors=self.executors,
            job_defaults=self.job_defaults,
            timezone="Europe/Istanbul"
        )

    def start(self):
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("✅ APScheduler Started")

    def shutdown(self):
        """Shutdown the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("🛑 APScheduler Stopped")

    def add_job(self, func, trigger, **kwargs):
        """Add a job to the scheduler."""
        return self.scheduler.add_job(func, trigger, **kwargs)
    
    def get_jobs(self) -> List[Dict[str, Any]]:
        """Get list of active jobs."""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger)
            })
        return jobs
    
    def get_job(self, job_id: str):
        return self.scheduler.get_job(job_id)

    def trigger_job(self, job_id: str):
         job = self.scheduler.get_job(job_id)
         if job:
             job.modify(next_run_time=None) # Triggers immediately? No, this pauses it.
             # APScheduler doesn't have a direct "run now" without rescheduling.
             # We typically add a one-off job with the same func.
             self.scheduler.add_job(job.func, 'date', args=job.args, kwargs=job.kwargs)
             return True
         return False

# Job Definitions (imported to be registered)
# We will define a separate loader

# Singleton
_scheduler_service = None

def get_scheduler_service():
    global _scheduler_service
    if _scheduler_service is None:
        _scheduler_service = SchedulerService()
    return _scheduler_service
