#!/usr/bin/env python
"""Initialize the NFL Analyzer database."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from nfl_analyzer.core.database import db
from nfl_analyzer.core.logging import setup_logging


async def init_database():
    """Initialize the database with tables."""
    
    print("Initializing NFL Analyzer database...")
    
    # Setup logging
    setup_logging()
    
    # Create tables
    print("Creating database tables...")
    await db.create_tables()
    
    # Check connection
    if await db.check_connection():
        print("✅ Database initialized successfully!")
        print(f"   Database location: {db.database_url}")
    else:
        print("❌ Failed to initialize database")
        sys.exit(1)
    
    # Close connection
    await db.close()


if __name__ == "__main__":
    asyncio.run(init_database())