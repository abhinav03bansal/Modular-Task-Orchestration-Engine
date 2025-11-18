# tests/test_scheduler.py
"""
Unit tests for the Scheduler component.
"""

import pytest
import time
from datetime import datetime
from app.core.scheduler import Scheduler
from app.db.database import Database
from app.core.executor import Executor
from app.core.plugin_loader import PluginLoader


@pytest.fixture
def setup():
    """Setup test environment with in-memory database."""
    db = Database(":memory:")
    plugin_loader = PluginLoader()
    executor = Executor(db, plugin_loader, max_workers=2)
    scheduler = Scheduler(db, executor, poll_interval=1)
    return db, scheduler, executor


def test_scheduler_initialization(setup):
    """Test scheduler can be initialized."""
    db, scheduler, executor = setup
    assert scheduler.db is not None
    assert scheduler.executor is not None
    assert scheduler.poll_interval == 1
    assert not scheduler.running


def test_scheduler_start_stop(setup):
    """Test scheduler can start and stop properly."""
    db, scheduler, executor = setup
    
    scheduler.start()
    assert scheduler.running
    assert scheduler.thread is not None
    
    time.sleep(0.5)
    
    scheduler.stop()
    assert not scheduler.running


def test_task_scheduling(setup):
    """Test that scheduler schedules tasks correctly."""
    db, scheduler, executor = setup
    
    # Create a task with 5 second interval
    task_id = db.create_task("test_task", "sample_task", "5s")
    
    # Start scheduler briefly
    scheduler.start()
    time.sleep(2)  # Wait for at least one poll cycle
    scheduler.stop()
    
    # Check task was scheduled (last_run should be updated)
    task = db.get_task(task_id)
    assert task['last_run'] is not None


def test_should_run_simple_interval(setup):
    """Test _should_run logic with simple intervals."""
    db, scheduler, executor = setup
    
    # Create task without last_run
    task = {
        'id': 1,
        'name': 'test',
        'schedule': '60s',
        'last_run': None
    }
    
    # Should run if never run before
    assert scheduler._should_run(task, datetime.now())
    
    # Update last_run to now
    task['last_run'] = datetime.now().isoformat()
    
    # Should not run immediately
    assert not scheduler._should_run(task, datetime.now())


def test_scheduler_handles_errors_gracefully(setup):
    """Test scheduler continues running even if a task fails."""
    db, scheduler, executor = setup
    
    # Create task with invalid plugin
    db.create_task("bad_task", "nonexistent_plugin", "1s")
    
    # Scheduler should not crash
    scheduler.start()
    time.sleep(2)
    assert scheduler.running
    scheduler.stop()


def test_multiple_tasks_scheduling(setup):
    """Test scheduler handles multiple tasks."""
    db, scheduler, executor = setup
    
    # Create multiple tasks
    task1_id = db.create_task("task1", "sample_task", "5s")
    task2_id = db.create_task("task2", "sample_task", "5s")
    
    scheduler.start()
    time.sleep(2)
    scheduler.stop()
    
    # Both tasks should have been scheduled
    task1 = db.get_task(task1_id)
    task2 = db.get_task(task2_id)
    
    assert task1['last_run'] is not None
    assert task2['last_run'] is not None
