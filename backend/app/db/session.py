import asyncio
import sqlite3
from pathlib import Path

from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from alembic import command
from app.core.config import Settings
from app.db import models as _models  # noqa: F401
from app.db.base import Base

SessionFactory = async_sessionmaker[AsyncSession]


def _ensure_sqlite_parent(database_url: str) -> None:
    database = make_url(database_url).database
    if not database or database == ":memory:":
        return
    Path(database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def create_database(settings: Settings) -> tuple[AsyncEngine, SessionFactory]:
    _ensure_sqlite_parent(settings.database_url)
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    return engine, async_sessionmaker(engine, expire_on_commit=False)


def _upgrade_file_database(database_url: str) -> None:
    database = make_url(database_url).database
    if database:
        database_path = Path(database).expanduser().resolve()
        if database_path.exists():
            with sqlite3.connect(database_path) as connection:
                tables = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    ).fetchall()
                }
            expected_tables = {
                "learner_profiles",
                "conversation_sessions",
                "conversation_turns",
                "mistake_patterns",
                "vocabulary_items",
            }
        else:
            tables = set()
            expected_tables = set()

    config_path = Path(__file__).resolve().parents[2] / "alembic.ini"
    config = Config(str(config_path))
    config.attributes["database_url"] = database_url
    if expected_tables and expected_tables.issubset(tables) and "alembic_version" not in tables:
        command.stamp(config, "head")
    command.upgrade(config, "head")


async def initialize_database(
    engine: AsyncEngine, session_factory: SessionFactory, database_url: str
) -> None:
    from app.repositories.learner_profile import LearnerProfileRepository

    if make_url(database_url).database == ":memory:":
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
    else:
        await asyncio.to_thread(_upgrade_file_database, database_url)
    async with session_factory() as session:
        repository = LearnerProfileRepository(session)
        await repository.get_or_create_default()
        await session.commit()


async def check_database_readiness(session_factory: SessionFactory) -> bool:
    try:
        async with session_factory() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
