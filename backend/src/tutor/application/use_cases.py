"""Casos de uso de sesiones de práctica."""

from collections.abc import Sequence
from uuid import UUID

from tutor.application.ports import SessionRepository
from tutor.domain.entities import PracticeGoal, PracticeSession


class CreateSession:
    def __init__(self, repository: SessionRepository) -> None:
        self._repository = repository

    async def execute(self, goal: PracticeGoal, level: str) -> PracticeSession:
        session = PracticeSession(goal=goal, level=level)
        return await self._repository.add(session)


class ListSessions:
    def __init__(self, repository: SessionRepository) -> None:
        self._repository = repository

    async def execute(self, limit: int = 50) -> Sequence[PracticeSession]:
        if not 1 <= limit <= 100:
            raise ValueError("El límite debe estar entre 1 y 100.")
        return await self._repository.list_recent(limit)


class GetSession:
    def __init__(self, repository: SessionRepository) -> None:
        self._repository = repository

    async def execute(self, session_id: UUID) -> PracticeSession | None:
        return await self._repository.get(session_id)
