# app/db/database.py
"""
Database layer for task and execution management.
Uses SQLite for simplicity and portability.
"""

import sqlite3
from typing import List, Dict, Optional
from app.utils.logger import get_logger

logger = get_logger(__name__)


class Database:
    """
    SQLite database wrapper for task orchestration.
    Manages tasks table and executions table.
    """
    
    def __init__(self, db_path: str = "orchestrator.db"):
        """
        Initialize database connection and create tables.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.init_db()
        
    def init_db(self):
        """Initialize database schema with required tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tasks table - stores task configurations
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                module_name TEXT NOT NULL,
                schedule TEXT NOT NULL,
                enabled BOOLEAN DEFAULT 1,
                retries INTEGER DEFAULT 3,
                retry_delay INTEGER DEFAULT 5,
                last_run TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Executions table - stores task execution logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT,
                status TEXT,
                output TEXT,
                error_log TEXT,
                FOREIGN KEY (task_id) REFERENCES tasks(id)
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Database initialized")
        
    def get_connection(self):
        """
        Get database connection with row factory.
        
        Returns:
            sqlite3.Connection: Database connection
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
        
    def create_task(self, name: str, module_name: str, schedule: str, 
                    enabled: bool = True, retries: int = 3, 
                    retry_delay: int = 5) -> int:
        """
        Create a new task in the database.
        
        Args:
            name: Human-readable task name
            module_name: Plugin module name
            schedule: Schedule expression (e.g., "60s", "*/5 * * * *")
            enabled: Whether task is active
            retries: Maximum retry attempts
            retry_delay: Base delay between retries (seconds)
            
        Returns:
            int: ID of created task
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO tasks (name, module_name, schedule, enabled, retries, retry_delay)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (name, module_name, schedule, enabled, retries, retry_delay))
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id
        
    def get_enabled_tasks(self) -> List[Dict]:
        """
        Get all enabled tasks.
        
        Returns:
            List[Dict]: List of task dictionaries
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tasks WHERE enabled = 1')
        tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return tasks
        
    def get_all_tasks(self) -> List[Dict]:
        """
        Get all tasks (enabled and disabled).
        
        Returns:
            List[Dict]: List of task dictionaries
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tasks ORDER BY id DESC')
        tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return tasks
        
    def get_task(self, task_id: int) -> Optional[Dict]:
        """
        Get a single task by ID.
        
        Args:
            task_id: Task ID
            
        Returns:
            Optional[Dict]: Task dictionary or None if not found
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
        
    def toggle_task(self, task_id: int) -> bool:
        """
        Toggle task enabled status.
        
        Args:
            task_id: Task ID
            
        Returns:
            bool: True if task was found and toggled
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE tasks SET enabled = NOT enabled WHERE id = ?', (task_id,))
        conn.commit()
        success = cursor.rowcount > 0
        conn.close()
        return success
        
    def update_task_last_run(self, task_id: int, timestamp: str):
        """
        Update the last run timestamp for a task.
        
        Args:
            task_id: Task ID
            timestamp: ISO format timestamp
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE tasks SET last_run = ? WHERE id = ?', (timestamp, task_id))
        conn.commit()
        conn.close()
        
    def create_execution(self, task_id: int, start_time: str) -> int:
        """
        Create a new execution record.
        
        Args:
            task_id: Task ID
            start_time: ISO format start timestamp
            
        Returns:
            int: Execution record ID
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO executions (task_id, start_time, status)
            VALUES (?, ?, 'RUNNING')
        ''', (task_id, start_time))
        execution_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return execution_id
        
    def update_execution(self, execution_id: int, end_time: str, status: str, 
                        output: Optional[str], error_log: Optional[str]):
        """
        Update execution record with results.
        
        Args:
            execution_id: Execution record ID
            end_time: ISO format end timestamp
            status: Execution status (SUCCESS, FAILED, RETRY)
            output: Task output or result
            error_log: Error traceback if failed
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE executions 
            SET end_time = ?, status = ?, output = ?, error_log = ?
            WHERE id = ?
        ''', (end_time, status, output, error_log, execution_id))
        conn.commit()
        conn.close()
        
    def get_task_executions(self, task_id: int, limit: int = 50) -> List[Dict]:
        """
        Get execution logs for a specific task.
        
        Args:
            task_id: Task ID
            limit: Maximum number of records to return
            
        Returns:
            List[Dict]: List of execution dictionaries
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM executions 
            WHERE task_id = ? 
            ORDER BY start_time DESC 
            LIMIT ?
        ''', (task_id, limit))
        executions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return executions
        
    def get_recent_executions(self, limit: int = 100) -> List[Dict]:
        """
        Get recent executions across all tasks.
        
        Args:
            limit: Maximum number of records to return
            
        Returns:
            List[Dict]: List of execution dictionaries with task names
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT e.*, t.name as task_name 
            FROM executions e
            JOIN tasks t ON e.task_id = t.id
            ORDER BY e.start_time DESC 
            LIMIT ?
        ''', (limit,))
        executions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return executions
