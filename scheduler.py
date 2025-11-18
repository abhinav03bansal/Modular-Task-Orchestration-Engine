# app/core/scheduler.py
"""
Scheduler component that polls for tasks and schedules their execution.
Supports both simple interval-based scheduling and cron patterns.
"""

import time
import threading
from datetime import datetime
from croniter import croniter
from typing import Dict, List
from app.db.database import Database
from app.utils.logger import get_logger

logger = get_logger(__name__)


class Scheduler:
    """
    Task scheduler that runs in background thread.
    Polls database periodically and submits tasks to executor.
    """
    
    def __init__(self, db: Database, executor, poll_interval: int = 5):
        """
        Initialize scheduler.
        
        Args:
            db: Database instance
            executor: Executor instance for running tasks
            poll_interval: How often to check for tasks (seconds)
        """
        self.db = db
        self.executor = executor
        self.poll_interval = poll_interval
        self.running = False
        self.thread = None
        
    def start(self):
        """Start the scheduler in a background thread."""
        if self.running:
            logger.warning("Scheduler already running")
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        logger.info("Scheduler started")
        
    def stop(self):
        """Stop the scheduler and wait for thread to finish."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=10)
        logger.info("Scheduler stopped")
        
    def _run(self):
        """Main scheduler loop - runs continuously while active."""
        while self.running:
            try:
                self._check_and_schedule_tasks()
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
            time.sleep(self.poll_interval)
            
    def _check_and_schedule_tasks(self):
        """Check which tasks need to run and submit them to executor."""
        tasks = self.db.get_enabled_tasks()
        now = datetime.now()
        
        for task in tasks:
            try:
                if self._should_run(task, now):
                    logger.info(f"Scheduling task: {task['name']}")
                    self.executor.submit_task(task)
                    self.db.update_task_last_run(task['id'], now.isoformat())
            except Exception as e:
                logger.error(f"Error scheduling task {task['name']}: {e}")
                
    def _should_run(self, task: Dict, now: datetime) -> bool:
        """
        Determine if task should run based on schedule.
        
        Supports:
        - Simple intervals: "60s", "5m", "1h"
        - Cron expressions: "*/5 * * * *"
        
        Args:
            task: Task dictionary from database
            now: Current datetime
            
        Returns:
            bool: True if task should run
        """
        schedule = task.get('schedule', '')
        last_run = task.get('last_run')
        
        # Simple interval format: "60s", "5m", "1h"
        if schedule.endswith('s'):
            interval = int(schedule[:-1])
        elif schedule.endswith('m'):
            interval = int(schedule[:-1]) * 60
        elif schedule.endswith('h'):
            interval = int(schedule[:-1]) * 3600
        else:
            # Try cron format
            try:
                if not last_run:
                    return True
                cron = croniter(schedule, datetime.fromisoformat(last_run))
                next_run = cron.get_next(datetime)
                return now >= next_run
            except Exception:
                logger.error(f"Invalid schedule format: {schedule}")
                return False
                
        if not last_run:
            return True
            
        last_run_dt = datetime.fromisoformat(last_run)
        return (now - last_run_dt).total_seconds() >= interval
