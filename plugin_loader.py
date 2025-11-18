# app/core/plugin_loader.py
"""
Plugin loader that auto-discovers and loads task classes from plugins directory.
Uses reflection to dynamically import task modules.
"""

import os
import importlib.util
import inspect
from typing import Dict, List
from app.core.task_base import TaskBase
from app.utils.logger import get_logger

logger = get_logger(__name__)


class PluginLoader:
    """
    Dynamically loads task plugins from the plugins directory.
    Uses Python reflection to discover TaskBase subclasses.
    """
    
    def __init__(self, plugin_dir: str = "app/plugins"):
        """
        Initialize plugin loader and discover plugins.
        
        Args:
            plugin_dir: Directory containing plugin files
        """
        self.plugin_dir = plugin_dir
        self.tasks: Dict[str, type] = {}
        self.load_plugins()
        
    def load_plugins(self):
        """
        Scan plugin directory and load all task classes.
        Creates directory if it doesn't exist.
        """
        if not os.path.exists(self.plugin_dir):
            os.makedirs(self.plugin_dir)
            logger.warning(f"Plugin directory created: {self.plugin_dir}")
            return
            
        for filename in os.listdir(self.plugin_dir):
            if filename.endswith('.py') and not filename.startswith('__'):
                self._load_plugin_file(filename)
                
        logger.info(f"Loaded {len(self.tasks)} task plugins")
        
    def _load_plugin_file(self, filename: str):
        """
        Load a single plugin file using importlib.
        
        Args:
            filename: Name of the plugin file (e.g., 'my_task.py')
        """
        try:
            module_name = filename[:-3]  # Remove .py extension
            file_path = os.path.join(self.plugin_dir, filename)
            
            # Dynamic import
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find all TaskBase subclasses using reflection
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, TaskBase) and obj != TaskBase:
                    task_name = getattr(obj, 'name', module_name)
                    self.tasks[module_name] = obj
                    logger.info(f"Loaded task: {task_name} from {filename}")
                    
        except Exception as e:
            logger.error(f"Failed to load plugin {filename}: {e}")
            
    def get_task_instance(self, module_name: str) -> TaskBase:
        """
        Get an instance of a task by its module name.
        
        Args:
            module_name: Name of the module (filename without .py)
            
        Returns:
            TaskBase: Instance of the task class
            
        Raises:
            ValueError: If task not found
        """
        if module_name not in self.tasks:
            raise ValueError(f"Task {module_name} not found")
        return self.tasks[module_name]()
        
    def list_tasks(self) -> List[Dict]:
        """
        List all available task plugins.
        
        Returns:
            List[Dict]: List of task metadata dictionaries
        """
        return [
            {
                'module_name': module_name,
                'name': getattr(task_class, 'name', module_name),
                'class_name': task_class.__name__
            }
            for module_name, task_class in self.tasks.items()
        ]
