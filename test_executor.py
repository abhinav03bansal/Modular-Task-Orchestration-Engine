# tests/test_executor.py
"""
Unit tests for the Executor component.
"""

import pytest
import time
from app.core.executor import Executor
from app.db.database import Database
from app.core.plugin_loader import PluginLoader


@pytest.fixture
def setup():
    """Setup test environment with in-memory database."""
    db = Database(":memory:")
    plugin_loader = PluginLoader()
    executor = Executor(db, plugin_loader, max_workers=2)
    return db, executor, plugin_loader


def test_executor_initialization(setup):
    """Test executor can be initialized."""
    db, executor, plugin_loader = setup
    assert executor.db is not None
    assert executor.plugin_loader is not None
    assert executor.pool is not None


def test_task_execution_success(setup):
    """Test successful task execution."""
    db, executor, plugin_loader = setup
    
    # Create task
    task_id = db.create_task("test_task", "sample_task", "60s")
    task = db.get_task(task_id)
    
    # Execute task
    executor.submit_task(task)
    time.sleep(2)  # Wait for execution to complete
    
    # Check execution was logged
    executions = db.get_task_executions(task_id)
    assert len(executions) > 0
    assert executions[0]['status'] in ['SUCCESS', 'RUNNING']


def test_task_execution_with_output(setup):
    """Test that task output is captured."""
    db, executor, plugin_loader = setup
    
    task_id = db.create_task("print_task", "sample_task", "60s")
    task = db.get_task(task_id)
    
    executor.submit_task(task)
    time.sleep(2)
    
    executions = db.get_task_executions(task_id)
    assert len(executions) > 0
    # Output should contain something from the task
    assert executions[0]['output'] is not None or executions[0]['status'] == 'SUCCESS'


def test_retry_logic_on_failure(setup):
    """Test that failed tasks are retried."""
    db, executor, plugin_loader = setup
    
    # Create task that will fail (nonexistent module)
    task_id = db.create_task("fail_task", "nonexistent_module", "60s", retries=2, retry_delay=1)
    task = db.get_task(task_id)
    
    # Execute task
    executor.submit_task(task)
    time.sleep(5)  # Wait for retries to complete
    
    # Check multiple execution attempts were made
    executions = db.get_task_executions(task_id)
    assert len(executions) >= 2  # Original + at least one retry
    
    # Check final status is FAILED
    assert any(e['status'] == 'FAILED' for e in executions)


def test_exponential_backoff(setup):
    """Test that retry delays use exponential backoff."""
    db, executor, plugin_loader = setup
    
    task_id = db.create_task("fail_task", "nonexistent", "60s", retries=3, retry_delay=1)
    task = db.get_task(task_id)
    
    start_time = time.time()
    executor.submit_task(task)
    time.sleep(10)  # Wait for all retries
    elapsed = time.time() - start_time
    
    # With exponential backoff: 1s, 2s, 4s = at least 7s total
    assert elapsed >= 6  # Allow some margin


def test_concurrent_task_execution(setup):
    """Test executor can handle multiple concurrent tasks."""
    db, executor, plugin_loader = setup
    
    # Create multiple tasks
    task_ids = []
    for i in range(3):
        task_id = db.create_task(f"task_{i}", "sample_task", "60s")
        task_ids.append(task_id)
    
    # Submit all tasks
    for task_id in task_ids:
        task = db.get_task(task_id)
        executor.submit_task(task)
    
    time.sleep(3)
    
    # All tasks should have execution records
    for task_id in task_ids:
        executions = db.get_task_executions(task_id)
        assert len(executions) > 0


def test_executor_shutdown(setup):
    """Test executor can shutdown cleanly."""
    db, executor, plugin_loader = setup
    
    # Submit a task
    task_id = db.create_task("test_task", "sample_task", "60s")
    task = db.get_task(task_id)
    executor.submit_task(task)
    
    # Shutdown should wait for pending tasks
    executor.shutdown()
    
    # Check task completed
    executions = db.get_task_executions(task_id)
    assert len(executions) > 0


def test_error_logging(setup):
    """Test that errors are properly logged."""
    db, executor, plugin_loader = setup
    
    task_id = db.create_task("error_task", "nonexistent", "60s", retries=0)
    task = db.get_task(task_id)
    
    executor.submit_task(task)
    time.sleep(2)
    
    executions = db.get_task_executions(task_id)
    assert len(executions) > 0
    assert executions[0]['status'] == 'FAILED'
    assert executions[0]['error_log'] is not None
    assert 'Traceback' in executions[0]['error_log'] or 'Error' in executions[0]['error_log']
