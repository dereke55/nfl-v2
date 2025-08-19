import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import MetaData, create_engine, event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

from nfl_analyzer.core.config import settings


class Base(DeclarativeBase):
    """Base class for all database models."""

    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class Database:
    """Database connection manager."""

    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or settings.database.url
        self._engine: Optional[AsyncEngine] = None
        self._sessionmaker: Optional[async_sessionmaker] = None
        self._sync_engine = None
        self._sync_sessionmaker = None

    @property
    def engine(self) -> AsyncEngine:
        """Get or create the async database engine."""
        if self._engine is None:
            # Configure engine based on database type
            if "sqlite" in self.database_url:
                # SQLite specific configuration
                connect_args = {"check_same_thread": False}
                self._engine = create_async_engine(
                    self.database_url,
                    echo=settings.database.echo,
                    poolclass=NullPool,
                    connect_args=connect_args,
                )
            else:
                # PostgreSQL/MySQL configuration
                self._engine = create_async_engine(
                    self.database_url,
                    echo=settings.database.echo,
                    poolclass=QueuePool,
                    pool_size=settings.database.pool_size,
                    max_overflow=settings.database.max_overflow,
                )

            # Enable foreign keys for SQLite
            if "sqlite" in self.database_url:

                @event.listens_for(self._engine.sync_engine, "connect")
                def set_sqlite_pragma(dbapi_conn, connection_record):
                    cursor = dbapi_conn.cursor()
                    cursor.execute("PRAGMA foreign_keys=ON")
                    cursor.close()

        return self._engine

    @property
    def sessionmaker(self) -> async_sessionmaker:
        """Get or create the async session maker."""
        if self._sessionmaker is None:
            self._sessionmaker = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False,
            )
        return self._sessionmaker

    @property
    def sync_engine(self):
        """Get or create the sync database engine (for migrations)."""
        if self._sync_engine is None:
            # Convert async URL to sync URL
            sync_url = self.database_url.replace("+aiosqlite", "")
            sync_url = sync_url.replace("+asyncpg", "")
            sync_url = sync_url.replace("+aiomysql", "")

            if "sqlite" in sync_url:
                connect_args = {"check_same_thread": False}
            else:
                connect_args = {}

            self._sync_engine = create_engine(
                sync_url,
                echo=settings.database.echo,
                connect_args=connect_args,
            )

        return self._sync_engine

    @property
    def sync_sessionmaker(self) -> sessionmaker:
        """Get or create the sync session maker (for migrations)."""
        if self._sync_sessionmaker is None:
            self._sync_sessionmaker = sessionmaker(
                bind=self.sync_engine,
                autocommit=False,
                autoflush=False,
            )
        return self._sync_sessionmaker

    async def create_tables(self) -> None:
        """Create all database tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def drop_tables(self) -> None:
        """Drop all database tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)

    async def check_connection(self) -> bool:
        """Check if database connection is working."""
        try:
            async with self.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Create a new database session."""
        async with self.sessionmaker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def close(self) -> None:
        """Close the database connection."""
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._sessionmaker = None

        if self._sync_engine:
            self._sync_engine.dispose()
            self._sync_engine = None
            self._sync_sessionmaker = None


# Global database instance
db = Database()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for FastAPI to get database session."""
    async with db.session() as session:
        yield session


def get_db_context():
    """Get database session context manager for use in async functions."""
    return db.session()


def get_sync_db() -> Session:
    """Get a synchronous database session (for migrations/scripts)."""
    session = db.sync_sessionmaker()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()