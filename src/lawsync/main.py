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


# Future routers will be included here under /api/v1
# from lawsync.api.routes import ...
# app.include_router(..., prefix="/api/v1")
