# app/main.py
"""
Main application entry point.
Initializes and starts the task orchestration engine.
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from app.core.scheduler import Scheduler
from app.core.executor import Executor
from app.core.plugin_loader import PluginLoader
from app.db.database import Database
from app.api.routes import router, init_routes
from app.utils.logger import get_logger
import os

logger = get_logger(__name__)

# Initialize core components
db = Database()
plugin_loader = PluginLoader()
executor = Executor(db, plugin_loader, max_workers=4)
scheduler = Scheduler(db, executor, poll_interval=5)

# Initialize FastAPI application
app = FastAPI(
    title="Task Orchestration Engine",
    description="A modular task orchestration system with scheduling and execution capabilities",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize API routes with dependencies
init_routes(db, plugin_loader)
app.include_router(router, prefix="/api")

# Serve static dashboard files
if os.path.exists("dashboard"):
    app.mount("/static", StaticFiles(directory="dashboard"), name="static")
    
    @app.get("/")
    async def serve_dashboard():
        """Redirect root to dashboard."""
        return RedirectResponse(url="/static/index.html")


@app.on_event("startup")
async def startup_event():
    """
    Start the scheduler when application starts.
    Scheduler runs in background thread and polls for tasks.
    """
    logger.info("=" * 60)
    logger.info("Starting Task Orchestration Engine")
    logger.info("=" * 60)
    logger.info(f"Database: {db.db_path}")
    logger.info(f"Plugins loaded: {len(plugin_loader.tasks)}")
    logger.info(f"Executor workers: 4")
    logger.info(f"Scheduler poll interval: 5 seconds")
    logger.info("=" * 60)
    
    scheduler.start()
    logger.info("Scheduler started successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Cleanup on application shutdown.
    Stops scheduler and waits for pending tasks to complete.
    """
    logger.info("Shutting down Task Orchestration Engine")
    scheduler.stop()
    executor.shutdown()
    logger.info("Shutdown complete")


if __name__ == "__main__":
    # Run the application
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        log_level="info"
    )
