# app/plugins/sample_task.py
"""
Sample task plugins demonstrating how to create custom tasks.
These tasks are automatically discovered by the plugin loader.
"""

from app.core.task_base import TaskBase
import time
from datetime import datetime


class PrintHelloTask(TaskBase):
    """Simple task that prints a hello message."""
    
    name = "print_hello"
    
    def run(self, **kwargs):
        """Print hello message with timestamp."""
        print("=" * 50)
        print("Hello from plugin!")
        print(f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 50)
        return "Task completed successfully"


class DataProcessingTask(TaskBase):
    """Simulates a data processing task with delay."""
    
    name = "data_processing"
    
    def run(self, **kwargs):
        """Simulate data processing with progress output."""
        print("Starting data processing...")
        
        # Simulate processing steps
        steps = ["Loading data", "Validating records", "Processing", "Saving results"]
        
        for i, step in enumerate(steps, 1):
            print(f"[{i}/{len(steps)}] {step}...")
            time.sleep(0.5)
        
        print("Data processing complete!")
        
        return {
            "processed_records": 100,
            "status": "success",
            "timestamp": datetime.now().isoformat()
        }


class HealthCheckTask(TaskBase):
    """Simple health check task for system monitoring."""
    
    name = "health_check"
    
    def run(self, **kwargs):
        """Perform basic health check."""
        import psutil
        import platform
        
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        print(f"System: {platform.system()} {platform.release()}")
        print(f"CPU Usage: {cpu_percent}%")
        print(f"Memory Usage: {memory.percent}%")
        print(f"Available Memory: {memory.available / (1024**3):.2f} GB")
        
        return {
            "status": "healthy",
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent
        }
