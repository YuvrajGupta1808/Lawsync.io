"""Database initialization — creates all tables."""

import asyncio
from lawsync.db.engine import engine
from lawsync.models.db import Base


async def create_all_tables():
    """Create all tables defined in the ORM models."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def init_db():
    """Synchronous entry point for table creation."""
    asyncio.run(create_all_tables())


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
