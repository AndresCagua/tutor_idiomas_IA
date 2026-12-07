from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from tutor.domain.entities import (
    MessageRole,
    OralAttempt,
    OralExercise,
    PracticeGoal,
    PracticeMessage,
    PracticeSession,
)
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


@pytest.mark.asyncio
async def test_repository_merges_stale_messages_and_oral_attempts() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as database_session:
        repository = SqlAlchemySessionRepository(database_session)
        created = await repository.add(
            PracticeSession(goal=PracticeGoal.TECHNICAL_INTERVIEW, level="B1", owner_id="user-a")
        )
        first = await repository.get(created.id, "user-a")
        stale = await repository.get(created.id, "user-a")
        assert first is not None and stale is not None
        first.oral_exercise = OralExercise("objective", "expected", "first")
        first.oral_exercise.add_attempt(OralAttempt("one", "good", "first"))
        first.add_message(PracticeMessage("one", MessageRole.STUDENT))
        await repository.save(first, "user-a")

        stale.add_message(PracticeMessage("two", MessageRole.STUDENT))
        await repository.save(stale, "user-a")
        merged = await repository.get(created.id, "user-a")

    await engine.dispose()
    assert merged is not None
    assert [message.content for message in merged.messages] == ["one", "two"]
    assert merged.oral_exercise is not None
    assert len(merged.oral_exercise.attempts) == 1


@pytest.mark.asyncio
async def test_repository_persists_merged_exercise_in_a_fresh_session() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as database_session:
        repository = SqlAlchemySessionRepository(database_session)
        created = await repository.add(
            PracticeSession(goal=PracticeGoal.CONVERSATION, level="B1", owner_id="user-a")
        )
        initial = await repository.get(created.id, "user-a")
        assert initial is not None
        initial.oral_exercise = OralExercise("objective", "expected", "first")
        initial.oral_exercise.add_attempt(OralAttempt("one", "good", "second"))
        await repository.save(initial, "user-a")

    async with factory() as database_session:
        repository = SqlAlchemySessionRepository(database_session)
        next_session = await repository.get(created.id, "user-a")
        assert next_session is not None and next_session.oral_exercise is not None
        next_session.oral_exercise.add_attempt(OralAttempt("two", "better", "third"))
        next_session.oral_exercise.next_step = "third"
        await repository.save(next_session, "user-a")

    async with factory() as database_session:
        repository = SqlAlchemySessionRepository(database_session)
        persisted = await repository.get(created.id, "user-a")

    await engine.dispose()
    assert persisted is not None and persisted.oral_exercise is not None
    assert [attempt.transcript for attempt in persisted.oral_exercise.attempts] == [
        "one",
        "two",
    ]
    assert persisted.oral_exercise.next_step == "third"
