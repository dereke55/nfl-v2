#!/usr/bin/env python
"""Initialize the database with all tables."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from nfl_analyzer.core.database import Database, Base
from nfl_analyzer.models import *  # Import all models to register them
from nfl_analyzer.models.fetcher import *  # Import fetcher models


async def init_database():
    """Initialize the database and create all tables."""
    db = Database()
    
    try:
        # Create all tables
        async with db.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        print("✓ Database initialized successfully")
        print(f"  Database location: {db.database_url}")
        
        # List tables created
        async with db.engine.connect() as conn:
            from sqlalchemy import text
            if "sqlite" in db.database_url:
                result = await conn.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table'")
                )
            else:
                result = await conn.execute(
                    text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
                )
            
            tables = [row[0] for row in result]
            print(f"  Tables created: {len(tables)}")
            for table in sorted(tables):
                print(f"    - {table}")
    
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(init_database())