from contextlib import asynccontextmanager
from typing import Any, Dict

import uvicorn
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging

from nfl_analyzer.api.endpoints import admin, analysis, audit, fetcher, matchups, players, queue, stats, teams, urls
from nfl_analyzer.core import settings
from nfl_analyzer.core.database import db
from nfl_analyzer.core.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    setup_logging()
    await db.create_tables()
    
    # Check database connection
    if not await db.check_connection():
        raise RuntimeError("Failed to connect to database")
    
    yield
    
    # Shutdown
    await db.close()


# Create FastAPI app
app = FastAPI(
    title="NFL Analyzer API",
    description="Comprehensive NFL data analysis framework",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.api.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add validation error handler to log failed requests
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Log validation errors for debugging."""
    logger = logging.getLogger(__name__)
    
    # Try to get the body for logging
    body = None
    try:
        body = await request.body()
        body_str = body.decode() if body else "No body"
    except:
        body_str = "Could not read body"
    
    logger.error(f"Validation error on {request.url.path}: {exc.errors()}")
    logger.error(f"Request body: {body_str}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors()}
    )


# Health check endpoint
@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    db_status = await db.check_connection()
    return {
        "status": "healthy" if db_status else "unhealthy",
        "database": "connected" if db_status else "disconnected",
        "version": "0.1.0",
    }


# Root endpoint
@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "message": "NFL Analyzer API",
        "version": "0.1.0",
        "docs": "/api/docs",
    }


# Include routers
app.include_router(
    teams.router,
    prefix="/api/v1/teams",
    tags=["teams"],
)
app.include_router(
    players.router,
    prefix="/api/v1/players",
    tags=["players"],
)
app.include_router(
    matchups.router,
    prefix="/api/v1/matchups",
    tags=["matchups"],
)
app.include_router(
    analysis.router,
    prefix="/api/v1/analysis",
    tags=["analysis"],
)
app.include_router(
    fetcher.router,
    prefix="/api/v1/fetch",
    tags=["fetcher"],
)
app.include_router(
    stats.router,
    prefix="/api/v1/stats",
    tags=["stats"],
)
app.include_router(
    admin.router,
    prefix="/api/v1/admin",
    tags=["admin"],
)
app.include_router(
    audit.router,
    prefix="/api/v1/audit",
    tags=["audit"],
)
app.include_router(
    queue.router,
    prefix="/api/v1/queue",
    tags=["queue"],
)
app.include_router(
    urls.router,
    tags=["urls"],
)


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """Handle general exceptions."""
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"},
    )


def run():
    """Run the application."""
    uvicorn.run(
        "nfl_analyzer.api.main:app",
        host=settings.api.host,
        port=settings.api.port,
        reload=settings.api.reload,
        log_level=settings.logging.level.lower(),
    )


if __name__ == "__main__":
    run()