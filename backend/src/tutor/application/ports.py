"""Puertos de aplicación para persistencia de sesiones."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from tutor.domain.entities import PracticeSession


class SessionRepository(Protocol):
    """Contrato que debe cumplir cualquier repositorio de sesiones."""

    async def add(self, session: PracticeSession) -> PracticeSession: ...

    async def list_recent(self, owner_id: str, limit: int = 50) -> Sequence[PracticeSession]: ...

    async def list_for_progress(self, owner_id: str) -> Sequence[PracticeSession]: ...

    async def get(self, session_id: UUID, owner_id: str) -> PracticeSession | None: ...

    async def save(self, session: PracticeSession, owner_id: str) -> PracticeSession: ...
