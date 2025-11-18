# app/core/task_base.py
"""
Base class for all tasks in the orchestration engine.
All custom tasks must inherit from this class.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class TaskBase(ABC):
    """
    Abstract base class for all tasks.
    
    Attributes:
        name (str): Unique identifier for the task
    """
    name: str = ""
    
    @abstractmethod
    def run(self, **kwargs) -> Any:
        """
        Execute the task logic.
        
        Args:
            **kwargs: Optional keyword arguments passed to the task
            
        Returns:
            Any: Task execution result
            
        Raises:
            NotImplementedError: Must be implemented by subclass
        """
        raise NotImplementedError("Task must implement run method")
