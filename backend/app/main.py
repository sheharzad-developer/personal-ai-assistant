from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import SessionDep
from app.api.router import api_router
from app.core.config import settings
from app.core.errors import ApiError, register_error_handlers
from app.core.logging import RequestLogMiddleware, setup_logging

setup_logging(settings.log_level)

app = FastAPI(
    title="Personal AI Executive Assistant",
    description="An Agentic AI personal productivity assistant.",
    version="1.0.0"
)

# Let the React app (a different origin in development) call the API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID", "Retry-After"],
)
# Added last, so it runs first: every request gets an id and one log line.
app.add_middleware(RequestLogMiddleware)
register_error_handlers(app)
app.include_router(api_router)


@app.get("/")
def home():
    return {
        "message": "Personal AI Assistant API is running!",
        "status": "healthy"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }


@app.get("/health/db")
def database_health_check(db: SessionDep):
    """Check that the API can reach PostgreSQL."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise ApiError(503, "database_unavailable", "Database unreachable")
    return {
        "status": "ok",
        "database": "connected"
    }
