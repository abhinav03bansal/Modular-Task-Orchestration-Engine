# app/api/models.py
"""
Pydantic models for API request/response validation.
"""

from pydantic import BaseModel, Field
from typing import Optional


class TaskCreate(BaseModel):
    """Request model for creating a new task."""
    
    name: str = Field(..., description="Task name", example="Daily Data Sync")
    module_name: str = Field(..., description="Plugin module name", example="sample_task")
    schedule: str = Field(
        ..., 
        description="Schedule (e.g., '60s', '5m', '*/5 * * * *')",
        example="60s"
    )
    enabled: bool = Field(default=True, description="Task enabled status")
    retries: int = Field(default=3, ge=0, description="Max retry attempts")
    retry_delay: int = Field(default=5, ge=1, description="Retry delay in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "Daily Report",
                "module_name": "sample_task",
                "schedule": "1h",
                "enabled": True,
                "retries": 3,
                "retry_delay": 5
            }
        }


class TaskResponse(BaseModel):
    """Response model for task data."""
    
    id: int
    name: str
    module_name: str
    schedule: str
    enabled: bool
    retries: int
    retry_delay: int
    last_run: Optional[str] = None
    created_at: str
    
    class Config:
        from_attributes = True


class ExecutionResponse(BaseModel):
    """Response model for execution log data."""
    
    id: int
    task_id: int
    start_time: str
    end_time: Optional[str] = None
    status: str
    output: Optional[str] = None
    error_log: Optional[str] = None
    
    class Config:
        from_attributes = True
