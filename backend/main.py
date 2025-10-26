import os
from pathlib import Path
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import core components
from core.config import settings
from core.database import init_db, get_db_session
from core.dependencies import get_schema_discovery, get_document_processor

# Create directories if they don't exist
for directory in [settings.DATA_DIR, settings.UPLOAD_DIR, settings.CACHE_DIR]:
    os.makedirs(directory, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifecycle context manager.
    Handles startup and shutdown events.
    """
    # Initialize database on startup
    print("Initializing database...")
    init_db()
    
    # Initialize services
    print("Initializing services...")
    # These will be created on first use via dependencies
    
    yield  # App is running
    
    # Cleanup on shutdown
    print("Shutting down...")
    # Any cleanup code can go here

# Create FastAPI app with Lifecycle events
app = FastAPI(
    title="NLP Query Engine API",
    description="API for querying employee data using natural language",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Import and include routers
from api.routes import ingestion, query, schema
from core.dependencies import Deps

# Include routers with dependencies
app.include_router(
    ingestion.router,
    prefix="/api",
    tags=["ingestion"],
    dependencies=[Depends(Deps.get_db)],
    responses={404: {"description": "Not found"}},
)

app.include_router(
    query.router,
    prefix="/api",
    tags=["query"],
    dependencies=[Depends(Deps.get_db)],
    responses={404: {"description": "Not found"}},
)

app.include_router(
    schema.router,
    prefix="/api",
    tags=["schema"],
    dependencies=[Depends(Deps.get_db)],
    responses={404: {"description": "Not found"}},
)

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "version": "0.1.0",
        "environment": settings.ENVIRONMENT,
    }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Welcome to the NLP Query Engine API",
        "docs": "/docs",
        "version": "0.1.0",
        "environment": settings.ENVIRONMENT,
        "openapi": "/openapi.json"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
