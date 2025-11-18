# app/core/executor.py
"""
Executor component that runs tasks with retry logic and error handling.
Uses thread pool for parallel execution and captures task output.
"""

import time
import traceback
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from typing import Dict
from app.db.database import Database
from app.utils.logger import get_logger
from io import StringIO
import sys

logger = get_logger(__name__)


class Executor:
    """
    Task executor with retry logic and error handling.
    Runs tasks in thread pool and logs results to database.
    """
    
    def __init__(self, db: Database, plugin_loader, max_workers: int = 4):
        """
        Initialize executor.
        
        Args:
            db: Database instance
            plugin_loader: Plugin loader for task instantiation
            max_workers: Maximum number of concurrent tasks
        """
        self.db = db
        self.plugin_loader = plugin_loader
        self.pool = ThreadPoolExecutor(max_workers=max_workers)
        
    def submit_task(self, task: Dict):
        """
        Submit a task for asynchronous execution.
        
        Args:
            task: Task dictionary from database
        """
        self.pool.submit(self._execute_task, task)
        
    def _execute_task(self, task: Dict):
        """
        Execute a single task with retry logic.
        
        Implements exponential backoff on failures.
        Logs all execution details to database.
        
        Args:
            task: Task dictionary from database
        """
        task_id = task['id']
        max_retries = task.get('retries', 3)
        retry_delay = task.get('retry_delay', 5)
        
        for attempt in range(max_retries + 1):
            execution_id = self._create_execution_record(task_id)
            
            try:
                # Capture stdout
                stdout_capture = StringIO()
                old_stdout = sys.stdout
                sys.stdout = stdout_capture
                
                start_time = datetime.now()
                
                # Load and run task
                task_instance = self.plugin_loader.get_task_instance(task['module_name'])
                result = task_instance.run()
                
                # Restore stdout
                sys.stdout = old_stdout
                output = stdout_capture.getvalue()
                
                end_time = datetime.now()
                
                # Log success
                self.db.update_execution(
                    execution_id,
                    end_time.isoformat(),
                    'SUCCESS',
                    output or str(result),
                    None
                )
                
                logger.info(f"Task {task['name']} completed successfully")
                return
                
            except Exception as e:
                sys.stdout = old_stdout
                error_log = traceback.format_exc()
                end_time = datetime.now()
                
                status = 'FAILED' if attempt == max_retries else 'RETRY'
                
                self.db.update_execution(
                    execution_id,
                    end_time.isoformat(),
                    status,
                    None,
                    error_log
                )
                
                if attempt < max_retries:
                    # Exponential backoff
                    wait_time = retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Task {task['name']} failed, "
                        f"retry {attempt + 1}/{max_retries} in {wait_time}s"
                    )
                    time.sleep(wait_time)
                else:
                    logger.error(
                        f"Task {task['name']} failed after {max_retries} retries: {e}"
                    )
                    
    def _create_execution_record(self, task_id: int) -> int:
        """
        Create a new execution record in database.
        
        Args:
            task_id: ID of the task being executed
            
        Returns:
            int: Execution record ID
        """
        return self.db.create_execution(task_id, datetime.now().isoformat())
        
    def shutdown(self):
        """Shutdown the executor and wait for pending tasks."""
        self.pool.shutdown(wait=True)
        logger.info("Executor shutdown complete")
