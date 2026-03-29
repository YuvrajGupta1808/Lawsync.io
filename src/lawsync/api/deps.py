from lawsync.db.engine import get_db
from lawsync.config import get_settings, Settings
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

async def get_db_session() -> AsyncSession:
    async for session in get_db():
        yield session

def get_app_settings() -> Settings:
    return get_settings()
