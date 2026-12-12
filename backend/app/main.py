from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api.routers import (
    applications,
    auth,
    automation,
    candidates,
    jobs,
    matching,
    notifications,
    resumes,
    skills,
)
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.base import Base
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine
from app.services.automation import start_scheduler, stop_scheduler

settings = get_settings()
configure_logging()
logger = get_logger("main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure database schema exists and seed baseline data
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "AI CareerMatch – Intelligent Resume Parser, Candidate Screening "
        "and Personalized Job Recommendation System"
    ),
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health"])
def root():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "docs": "/api/docs",
        "health": "/api/health",
    }


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }


@app.get("/docs", include_in_schema=False)
def docs_redirect():
    return RedirectResponse(url="/api/docs")


api_prefix = settings.API_PREFIX.rstrip("/")
app.include_router(auth.router, prefix=api_prefix)
app.include_router(resumes.router, prefix=api_prefix)
app.include_router(candidates.router, prefix=api_prefix)
app.include_router(jobs.router, prefix=api_prefix)
app.include_router(matching.router, prefix=api_prefix)
app.include_router(applications.router, prefix=api_prefix)
app.include_router(notifications.router, prefix=api_prefix)
app.include_router(automation.router, prefix=api_prefix)
app.include_router(skills.router, prefix=api_prefix)
