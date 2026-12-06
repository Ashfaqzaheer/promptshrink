"""
PromptShrink Backend - FastAPI Application Entry Point
"""
import os
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from watchfiles import awatch

from app.utils.logging import configure_logging, get_logger

# Load environment variables
load_dotenv()

# Configure structured logging
log_level = os.getenv("LOG_LEVEL", "INFO")
configure_logging(log_level)
logger = get_logger(__name__)

# Global flag to control file watching
_watching = False


async def watch_pricing_config():
    """Watch pricing configuration file for changes and reload."""
    from app.api.routes import compression_engine
    
    pricing_path = Path("config/pricing.json")
    
    if not pricing_path.exists():
        logger.warning(f"Pricing config not found at {pricing_path}, skipping watch")
        return
    
    logger.info(f"Starting file watcher for {pricing_path}")
    
    try:
        async for changes in awatch(pricing_path):
            if not _watching:
                break
            
            logger.info(f"Detected changes in pricing config: {changes}")
            try:
                await compression_engine.token_engine.reload_pricing()
                logger.info("Pricing configuration reloaded successfully")
            except Exception as e:
                logger.error(f"Failed to reload pricing config: {e}", exc_info=True)
    except Exception as e:
        logger.error(f"Error in pricing config watcher: {e}", exc_info=True)


async def watch_skills():
    """Watch skills directory and registry for changes and reload."""
    from app.api.routes import compression_engine
    
    skills_dir = Path("skills")
    registry_path = Path("skills-registry.yaml")
    
    # Watch both skills directory and registry file
    watch_paths = []
    if skills_dir.exists():
        watch_paths.append(skills_dir)
    if registry_path.exists():
        watch_paths.append(registry_path)
    
    if not watch_paths:
        logger.warning("Skills directory and registry not found, skipping watch")
        return
    
    logger.info(f"Starting file watcher for skills: {watch_paths}")
    
    try:
        async for changes in awatch(*watch_paths):
            if not _watching:
                break
            
            logger.info(f"Detected changes in skills: {changes}")
            try:
                await compression_engine.skill_registry.reload()
                logger.info("Skills reloaded successfully")
            except Exception as e:
                logger.error(f"Failed to reload skills: {e}", exc_info=True)
    except Exception as e:
        logger.error(f"Error in skills watcher: {e}", exc_info=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    global _watching
    
    # Startup
    logger.info("Starting PromptShrink API", event_type="startup")
    
    # Start file watchers as background tasks
    _watching = True
    pricing_watcher = asyncio.create_task(watch_pricing_config())
    skills_watcher = asyncio.create_task(watch_skills())
    
    logger.info("File watchers started for hot-reload")
    
    yield
    
    # Shutdown
    logger.info("Shutting down PromptShrink API", event_type="shutdown")
    
    # Stop file watchers
    _watching = False
    
    # Cancel watcher tasks
    pricing_watcher.cancel()
    skills_watcher.cancel()
    
    # Wait for tasks to complete
    try:
        await asyncio.gather(pricing_watcher, skills_watcher, return_exceptions=True)
    except asyncio.CancelledError:
        pass
    
    logger.info("File watchers stopped")


# Initialize FastAPI application
app = FastAPI(
    title="PromptShrink API",
    description="Semantic compression engine for LLM prompts",
    version="1.0.0",
    lifespan=lifespan
)

# Add security middleware (order matters - add from innermost to outermost)
from app.security import (
    SecurityHeadersMiddleware,
    RateLimitMiddleware,
    RequestSizeLimitMiddleware,
    InputSanitizationMiddleware
)

# Security headers (applied last, so added first)
app.add_middleware(SecurityHeadersMiddleware)

# Rate limiting
app.add_middleware(
    RateLimitMiddleware,
    requests_per_minute=60,
    requests_per_hour=1000
)

# Request size limiting (10MB max)
app.add_middleware(RequestSizeLimitMiddleware, max_size_mb=10.0)

# Input sanitization
app.add_middleware(InputSanitizationMiddleware)

# Configure CORS
frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

# Include API routes
from app.api.routes import router as api_router
app.include_router(api_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "PromptShrink API", "status": "running"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("BACKEND_PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
