# Task Orchestration Engine

A production-ready, modular task orchestration system similar to Apache Airflow. Schedule, execute, and monitor background tasks with retry logic, plugin support, and a web dashboard.

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green)
![License](https://img.shields.io/badge/license-MIT-blue)

## 🏗️ Architecture Overview

### Core Components

1. **Scheduler** (`app/core/scheduler.py`)
   - Polls database every 5 seconds
   - Determines which tasks should run based on schedule
   - Supports both simple intervals and cron expressions

2. **Executor** (`app/core/executor.py`)
   - Runs tasks in thread pool with configurable workers
   - Implements retry logic with exponential backoff
   - Captures task output and errors

3. **Plugin Loader** (`app/core/plugin_loader.py`)
   - Auto-discovers task plugins from `/plugins` directory
   - Uses Python reflection for dynamic loading
   - No restart needed to add new tasks (just reload)

4. **Database Layer** (`app/db/database.py`)
   - SQLite database for simplicity and portability
   - Stores task configurations and execution logs
   - Easy to migrate to PostgreSQL for production

5. **REST API** (`app/api/routes.py`)
   - FastAPI endpoints for task management
   - Full CRUD operations
   - Auto-generated API documentation

6. **Web Dashboard** (`dashboard/`)
   - Real-time monitoring interface
   - Task management UI
   - Execution log viewer
   - Auto-refresh every 5 seconds

### Data Flow

```
User Creates Task → DB → Scheduler Polls → Executor Runs → Logs to DB → Dashboard Displays
```

### Database Schema

**tasks table:**
```sql
- id: INTEGER PRIMARY KEY
- name: TEXT (unique task name)
- module_name: TEXT (plugin module name)
- schedule: TEXT (e.g., "60s", "5m", "*/5 * * * *")
- enabled: BOOLEAN (active status)
- retries: INTEGER (max retry attempts)
- retry_delay: INTEGER (base delay in seconds)
- last_run: TEXT (ISO timestamp of last execution)
- created_at: TEXT (ISO timestamp of creation)
```

**executions table:**
```sql
- id: INTEGER PRIMARY KEY
- task_id: INTEGER (foreign key to tasks)
- start_time: TEXT (ISO timestamp)
- end_time: TEXT (ISO timestamp)
- status: TEXT (SUCCESS, FAILED, RUNNING, RETRY)
- output: TEXT (task stdout/result)
- error_log: TEXT (traceback if failed)
```

## 🚀 Quick Start

### Installation

```bash
# Clone or extract project
cd task-orchestration-engine

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Run the Engine

```bash
# Start the API and scheduler
python -m app.main

# Output:
# ============================================================
# Starting Task Orchestration Engine
# ============================================================
# Database: orchestrator.db
# Plugins loaded: 3
# Executor workers: 4
# Scheduler poll interval: 5 seconds
# ============================================================
# INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Access the Dashboard

- **Web Dashboard**: http://localhost:8000
- **API Documentation**: http://localhost:8000/api/docs
- **Alternative API Docs**: http://localhost:8000/api/redoc

The scheduler starts automatically and begins polling for tasks to execute.

## 📝 Creating Custom Tasks

### 1. Create Plugin File

Create a new `.py` file in `app/plugins/`:

```python
# app/plugins/my_custom_task.py
from app.core.task_base import TaskBase
import requests

class FetchDataTask(TaskBase):
    name = "fetch_data"
    
    def run(self, **kwargs):
        """Fetch data from external API."""
        response = requests.get('https://api.example.com/data')
        print(f"Fetched {len(response.json())} records")
        return response.json()


class SendEmailTask(TaskBase):
    name = "send_email"
    
    def run(self, **kwargs):
        """Send daily report email."""
        # Your email logic here
        print("Sending daily report...")
        return {"status": "sent", "recipients": 5}
```

### 2. Restart Application

The plugin loader will automatically discover your tasks on restart:

```bash
# Stop the running application (Ctrl+C)
# Start again
python -m app.main
```

### 3. Register Task via Dashboard or API

**Option A: Using the Dashboard**
1. Click "➕ Add Task" button
2. Fill in task details:
   - Name: "Daily Data Fetch"
   - Plugin: Select "my_custom_task"
   - Schedule: "1h" (every hour)
   - Retries: 3
3. Click "Create Task"

**Option B: Using the API**

```bash
curl -X POST http://localhost:8000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Daily Data Fetch",
    "module_name": "my_custom_task",
    "schedule": "1h",
    "retries": 3,
    "retry_delay": 5
  }'
```

## 📊 Schedule Formats

### Simple Intervals

- `60s` - Every 60 seconds
- `5m` - Every 5 minutes  
- `1h` - Every hour
- `24h` - Once per day

### Cron Format

- `*/5 * * * *` - Every 5 minutes
- `0 9 * * *` - Daily at 9 AM
- `0 0 * * 0` - Weekly on Sunday at midnight
- `0 */6 * * *` - Every 6 hours

## 🔌 API Documentation

### List All Tasks

```http
GET /api/tasks
```

**Response:**
```json
[
  {
    "id": 1,
    "name": "Daily Report",
    "module_name": "sample_task",
    "schedule": "1h",
    "enabled": true,
    "retries": 3,
    "retry_delay": 5,
    "last_run": "2024-11-18T10:30:00",
    "created_at": "2024-11-18T09:00:00"
  }
]
```

### Create Task

```http
POST /api/tasks
Content-Type: application/json

{
  "name": "My Task",
  "module_name": "sample_task",
  "schedule": "60s",
  "retries": 3,
  "retry_delay": 5,
  "enabled": true
}
```

### Get Single Task

```http
GET /api/tasks/{id}
```

### Toggle Task (Enable/Disable)

```http
PATCH /api/tasks/{id}/toggle
```

### Get Task Execution Logs

```http
GET /api/tasks/{id}/logs?limit=50
```

**Response:**
```json
[
  {
    "id": 1,
    "task_id": 1,
    "start_time": "2024-11-18T10:30:00",
    "end_time": "2024-11-18T10:30:05",
    "status": "SUCCESS",
    "output": "Task completed successfully",
    "error_log": null
  }
]
```

### Get Recent Executions (All Tasks)

```http
GET /api/executions?limit=100
```

### List Available Plugins

```http
GET /api/plugins
```

**Response:**
```json
[
  {
    "module_name": "sample_task",
    "name": "print_hello",
    "class_name": "PrintHelloTask"
  }
]
```

### Health Check

```http
GET /api/health
```

**Response:**
```json
{
  "status": "healthy",
  "tasks_count": 5,
  "plugins_count": 3
}
```

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/

# Run with verbose output
pytest tests/ -v

# Run specific test file
pytest tests/test_scheduler.py

# Run with coverage report
pytest --cov=app tests/

# Run tests and generate HTML coverage report
pytest --cov=app --cov-report=html tests/
```

### Test Coverage

The project includes comprehensive unit tests:

- **Scheduler Tests** (`tests/test_scheduler.py`)
  - Scheduler initialization
  - Start/stop functionality
  - Task scheduling logic
  - Error handling
  - Multiple task support

- **Executor Tests** (`tests/test_executor.py`)
  - Task execution
  - Retry logic with exponential backoff
  - Output capture
  - Error logging
  - Concurrent execution
  - Graceful shutdown

- **Plugin Loader Tests** (`tests/test_plugin_loader.py`)
  - Plugin discovery
  - Dynamic loading
  - Instance creation
  - Error handling

## 📁 Project Structure

```
task-orchestration-engine/
│
├── app/
│   ├── core/
│   │   ├── task_base.py          # Base class for all tasks
│   │   ├── scheduler.py          # Task scheduling logic
│   │   ├── executor.py           # Task execution with retries
│   │   └── plugin_loader.py      # Dynamic plugin discovery
│   │
│   ├── api/
│   │   ├── routes.py             # FastAPI endpoints
│   │   └── models.py             # Pydantic models
│   │
│   ├── db/
│   │   └── database.py           # SQLite operations
│   │
│   ├── plugins/
│   │   └── sample_task.py        # Example plugins
│   │
│   ├── utils/
│   │   └── logger.py             # Logging configuration
│   │
│   └── main.py                   # Application entry point
│
├── dashboard/
│   ├── index.html                # Web UI structure
│   ├── style.css                 # Styling
│   └── app.js                    # Frontend logic
│
├── tests/
│   ├── test_scheduler.py         # Scheduler tests
│   ├── test_executor.py          # Executor tests
│   └── test_plugin_loader.py     # Plugin loader tests
│
├── requirements.txt              # Python dependencies
├── README.md                     # This file
└── orchestrator.db               # SQLite database (created on first run)
```

## 🎯 Features

✅ **Cron-like Scheduling** - Simple intervals and cron expressions  
✅ **Automatic Plugin Discovery** - Drop files in `/plugins`, auto-discovered on restart  
✅ **Robust Retry Logic** - Exponential backoff with configurable retries  
✅ **Thread-based Parallel Execution** - Configurable worker pool  
✅ **SQLite Database** - Persistent storage for tasks and logs  
✅ **RESTful API** - FastAPI with auto-generated documentation  
✅ **Real-time Web Dashboard** - Monitor and manage tasks visually  
✅ **Comprehensive Logging** - Capture stdout, errors, and tracebacks  
✅ **Unit Test Coverage** - pytest tests for all components  
✅ **Production-Ready Error Handling** - Graceful degradation  
✅ **Easy Extension** - Inherit from `TaskBase`, implement `run()`  

## 🔧 Configuration

### Scheduler Configuration

Edit `app/main.py`:

```python
# Poll interval (seconds)
scheduler = Scheduler(db, executor, poll_interval=5)
```

### Executor Configuration

```python
# Number of concurrent workers
executor = Executor(db, plugin_loader, max_workers=4)
```

### Database Configuration

```python
# Database file path
db = Database("orchestrator.db")

# Use in-memory database for testing
db = Database(":memory:")
```

### Server Configuration

```python
# Server host and port
uvicorn.run(app, host="0.0.0.0", port=8000)
```

## 🛡️ Error Handling

### Task Failures
- Automatically retried based on task configuration
- Exponential backoff: 5s, 10s, 20s, 40s, etc.
- Error logs captured with full traceback

### Plugin Errors
- Failed plugin loads logged without crashing system
- Invalid tasks skipped during discovery

### Database Errors
- Connection errors logged
- Transactions rolled back on failure

### API Errors
- Returns appropriate HTTP status codes
- Detailed error messages in response

## 📸 Dashboard Screenshots

### Main Dashboard View
- Task list with status indicators (Enabled/Disabled)
- Schedule information and last run timestamps
- Quick enable/disable toggle buttons
- View logs button for each task

### Task Creation Modal
- Simple form for adding new tasks
- Plugin dropdown populated from available plugins
- Schedule input with examples
- Configurable retry settings

### Execution Logs View
- Real-time execution status updates
- Success/Failure indicators with color coding
- Task output display in monospace font
- Error logs with full tracebacks
- Auto-refresh every 5 seconds

## 📚 Extension Ideas

Want to extend the orchestration engine? Here are some ideas:

- **Authentication/Authorization** - Add user login and role-based access
- **Task Dependencies (DAGs)** - Implement workflow dependencies
- **Email/Slack Notifications** - Alert on task failures
- **Distributed Execution** - Use Celery for distributed workers
- **Priority Queues** - Add task priority levels
- **Timeout Handling** - Kill tasks that run too long
- **Metrics & Monitoring** - Integrate Prometheus/Grafana
- **Web Hooks** - Trigger external services on task completion
- **Docker Support** - Run tasks in isolated containers
- **Database Migration** - Switch to PostgreSQL for production

## 🤝 Contributing

### Adding a New Plugin

1. Create file in `app/plugins/your_task.py`
2. Inherit from `TaskBase`
3. Implement `run()` method
4. Set `name` attribute
5. Restart application

### Running Development Server

```bash
# With auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Code Style

- Follow PEP 8 guidelines
- Add docstrings to all functions
- Include type hints where appropriate
- Write tests for new features

## 📄 License

MIT License - feel free to use in your projects.

## 👨‍💻 Developer Notes

### Technical Stack
- **Backend**: Python 3.8+, FastAPI, SQLite
- **Frontend**: Vanilla JavaScript, HTML5, CSS3
- **Testing**: pytest
- **Scheduling**: croniter for cron expression parsing

### Design Decisions
- **SQLite** chosen for simplicity (easily swappable with PostgreSQL)
- **Thread-based execution** (consider asyncio for I/O-bound tasks)
- **Auto-discovery** uses importlib reflection for plugin loading
- **No build step** required for dashboard (vanilla JS)
- **In-memory state** for simplicity (stateless API)

### Performance Considerations
- Thread pool size configurable (default: 4 workers)
- Database connection pooling not implemented (add for production)
- No caching layer (consider Redis for production)
- Suitable for 100s of tasks (not 1000s)

---

**Built for Product Development IC1 Role**

Demonstrates:
- ✅ Clean architecture and modular design
- ✅ Production-ready code with error handling
- ✅ RESTful API design
- ✅ Database schema design
- ✅ Plugin architecture with reflection
- ✅ Comprehensive testing
- ✅ Full documentation

**Questions?** Check the API documentation at `/api/docs` or explore the code!
