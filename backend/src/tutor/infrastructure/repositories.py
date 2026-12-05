"""Adaptador SQLAlchemy para el puerto de sesiones."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from tutor.domain.entities import PracticeSession
from tutor.infrastructure.mappers import to_domain, to_model
from tutor.infrastructure.models import SessionModel


class SqlAlchemySessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, entity: PracticeSession) -> PracticeSession:
        model = to_model(entity)
        self._session.add(model)
        await self._session.commit()
        await self._session.refresh(model, attribute_names=["messages"])
        return to_domain(model)

    async def list_recent(self, limit: int = 50) -> Sequence[PracticeSession]:
        result = await self._session.execute(
            select(SessionModel)
            .options(selectinload(SessionModel.messages))
            .order_by(SessionModel.created_at.desc())
            .limit(limit)
        )
        return [to_domain(model) for model in result.scalars().unique().all()]

    async def get(self, session_id: UUID) -> PracticeSession | None:
        result = await self._session.execute(
            select(SessionModel)
            .options(selectinload(SessionModel.messages))
            .where(SessionModel.id == session_id)
        )
        model = result.scalar_one_or_none()
        return to_domain(model) if model is not None else None

    async def save(self, entity: PracticeSession) -> PracticeSession:
        model = to_model(entity)
        await self._session.merge(model)
        await self._session.commit()
        return entity
