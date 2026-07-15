import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from .config import settings
from .exceptions import register_exception_handlers
from .routers import generate

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown."""
    logger.info(f"Starting LLM Agent (Ollama: {settings.ollama_base_url}, Model: {settings.ollama_model})")
    yield
    logger.info("Shutting down LLM Agent")


app = FastAPI(
    title="LLM Agent",
    description="LLM feedback microservice for JolGSM",
    version="0.1.0",
    lifespan=lifespan,
)

# Register exception handlers
register_exception_handlers(app)

# Include routers
app.include_router(generate.router)


@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """Simple health check endpoint."""
    return JSONResponse({"status": "healthy"})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "llm_agent.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=True,
    )
