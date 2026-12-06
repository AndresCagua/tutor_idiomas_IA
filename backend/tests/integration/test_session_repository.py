from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from tutor.domain.entities import PracticeGoal, PracticeSession
from tutor.infrastructure.models import Base
from tutor.infrastructure.repositories import SqlAlchemySessionRepository


@pytest.mark.asyncio
async def test_repository_creates_lists_and_gets_session() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as database_session:
        repository = SqlAlchemySessionRepository(database_session)
        created = await repository.add(
            PracticeSession(goal=PracticeGoal.VOCABULARY, level="A2", owner_id="user-a")
        )
        listed = await repository.list_recent("user-a")
        progress_sessions = await repository.list_for_progress("user-a")
        counts = await repository.get_progress_counts("user-a")
        foreign_counts = await repository.get_progress_counts("user-b")
        found = await repository.get(created.id, "user-a")
        missing = await repository.get(uuid4(), "user-a")

    await engine.dispose()
    assert len(listed) == 1
    assert len(progress_sessions) == 1
    assert counts.messages == 0
    assert counts.sessions_completed == 0
    assert foreign_counts.messages == 0
    assert found is not None
    assert found.id == created.id
    assert missing is None
