"""Puertos de aplicación para persistencia de sesiones."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from tutor.domain.entities import PracticeSession


class SessionRepository(Protocol):
    """Contrato que debe cumplir cualquier repositorio de sesiones."""

    async def add(self, session: PracticeSession) -> PracticeSession: ...

    async def list_recent(self, limit: int = 50) -> Sequence[PracticeSession]: ...

    async def get(self, session_id: UUID) -> PracticeSession | None: ...

    async def save(self, session: PracticeSession) -> PracticeSession: ...
