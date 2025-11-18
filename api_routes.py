# app/api/routes.py
"""
FastAPI routes for task management and monitoring.
Provides RESTful API for the orchestration engine.
"""

from fastapi import APIRouter, HTTPException
from typing import List
from app.api.models import TaskCreate, TaskResponse, ExecutionResponse
from app.db.database import Database
from app.core.plugin_loader import PluginLoader

router = APIRouter()

# Module-level variables (injected during initialization)
db: Database = None
plugin_loader: PluginLoader = None


def init_routes(database: Database, loader: PluginLoader):
    """
    Initialize routes with database and plugin loader dependencies.
    
    Args:
        database: Database instance
        loader: Plugin loader instance
    """
    global db, plugin_loader
    db = database
    plugin_loader = loader


@router.get("/tasks", response_model=List[TaskResponse], tags=["Tasks"])
async def list_tasks():
    """
    Get all tasks (enabled and disabled).
    
    Returns:
        List of all tasks with their configurations
    """
    tasks = db.get_all_tasks()
    return tasks


@router.post("/tasks", response_model=TaskResponse, tags=["Tasks"], status_code=201)
async def create_task(task: TaskCreate):
    """
    Create a new task.
    
    Args:
        task: Task configuration
        
    Returns:
        Created task with assigned ID
        
    Raises:
        HTTPException: If plugin not found or task creation fails
    """
    # Verify plugin exists
    if task.module_name not in plugin_loader.tasks:
        raise HTTPException(
            status_code=400, 
            detail=f"Plugin '{task.module_name}' not found. "
                   f"Available plugins: {list(plugin_loader.tasks.keys())}"
        )
    
    try:
        task_id = db.create_task(
            name=task.name,
            module_name=task.module_name,
            schedule=task.schedule,
            enabled=task.enabled,
            retries=task.retries,
            retry_delay=task.retry_delay
        )
        return db.get_task(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tasks/{task_id}", response_model=TaskResponse, tags=["Tasks"])
async def get_task(task_id: int):
    """
    Get a single task by ID.
    
    Args:
        task_id: Task ID
        
    Returns:
        Task configuration
        
    Raises:
        HTTPException: If task not found
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/tasks/{task_id}/toggle", response_model=TaskResponse, tags=["Tasks"])
async def toggle_task(task_id: int):
    """
    Toggle task enabled/disabled status.
    
    Args:
        task_id: Task ID
        
    Returns:
        Updated task
        
    Raises:
        HTTPException: If task not found
    """
    success = db.toggle_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Task not found")
    return db.get_task(task_id)


@router.get(
    "/tasks/{task_id}/logs", 
    response_model=List[ExecutionResponse], 
    tags=["Executions"]
)
async def get_task_logs(task_id: int, limit: int = 50):
    """
    Get execution logs for a specific task.
    
    Args:
        task_id: Task ID
        limit: Maximum number of logs to return (default: 50)
        
    Returns:
        List of execution logs
        
    Raises:
        HTTPException: If task not found
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return db.get_task_executions(task_id, limit)


@router.get("/executions", response_model=List[dict], tags=["Executions"])
async def get_recent_executions(limit: int = 100):
    """
    Get recent executions across all tasks.
    
    Args:
        limit: Maximum number of logs to return (default: 100)
        
    Returns:
        List of recent execution logs with task names
    """
    return db.get_recent_executions(limit)


@router.get("/plugins", tags=["Plugins"])
async def list_plugins():
    """
    Get all available task plugins.
    
    Returns:
        List of available plugins with metadata
    """
    return plugin_loader.list_tasks()


@router.get("/health", tags=["System"])
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        System health status
    """
    return {
        "status": "healthy",
        "tasks_count": len(db.get_all_tasks()),
        "plugins_count": len(plugin_loader.tasks)
    }
