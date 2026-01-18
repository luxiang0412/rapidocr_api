"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from rapidocr_api import __version__
from rapidocr_api.api.ocr import router as ocr_router
from rapidocr_api.config import settings
from rapidocr_api.core.concurrency import concurrency_manager
from rapidocr_api.core.ocr_engine import ocr_engine
from rapidocr_api.models.schemas import HealthResponse

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting OCR API server...")
    logger.info(f"Max concurrency: {settings.max_concurrency}")

    # Initialize components
    ocr_engine.initialize()
    concurrency_manager.initialize()

    logger.info("OCR API server started successfully")

    yield

    # Shutdown
    logger.info("Shutting down OCR API server...")
    concurrency_manager.shutdown()
    logger.info("OCR API server shutdown complete")


app = FastAPI(
    title="RapidOCR API",
    description="OCR API Server based on RapidOCR",
    version=__version__,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Include routers
app.include_router(ocr_router)


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health check",
    description="Check if the service is healthy.",
)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version=__version__,
    )


def run():
    """Run the server using uvicorn."""
    uvicorn.run(
        "rapidocr_api.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )


if __name__ == "__main__":
    run()
