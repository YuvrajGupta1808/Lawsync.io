"""FastAPI application entry-point for LawSync.io."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    # Lazy import to avoid circular deps — db module built in Task 2
    try:
        from lawsync.db import create_all_tables

        await create_all_tables()
    except Exception:
        pass  # db module may not be ready yet
    yield


app = FastAPI(
    title="LawSync.io API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Simple liveness probe."""
    return {"status": "ok", "service": "lawsync-api"}

from lawsync.api.routes.scraping import router as scraping_router
from lawsync.api.routes.documents import router as documents_router
from lawsync.api.routes.forms import router as forms_router

app.include_router(scraping_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(forms_router, prefix="/api/v1")
