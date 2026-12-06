"""Adaptador SQLAlchemy para el puerto de sesiones."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from tutor.application.progress_use_cases import ProgressSessionCounts
from tutor.domain.entities import MessageRole, PracticeSession
from tutor.infrastructure.mappers import to_domain, to_model
from tutor.infrastructure.models import MessageModel, SessionModel


class SqlAlchemySessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, entity: PracticeSession) -> PracticeSession:
        model = to_model(entity)
        self._session.add(model)
        await self._session.commit()
        await self._session.refresh(model, attribute_names=["messages"])
        return to_domain(model)

    async def list_recent(self, owner_id: str, limit: int = 50) -> Sequence[PracticeSession]:
        result = await self._session.execute(
            select(
                SessionModel.id,
                SessionModel.goal,
                SessionModel.level,
                SessionModel.owner_id,
                SessionModel.created_at,
            )
            .where(SessionModel.owner_id == owner_id)
            .order_by(SessionModel.created_at.desc())
            .limit(limit)
        )
        return [
            PracticeSession(
                id=row.id,
                goal=row.goal,
                level=row.level,
                owner_id=row.owner_id,
                created_at=row.created_at,
            )
            for row in result
        ]

    async def get_progress_counts(self, owner_id: str) -> ProgressSessionCounts:
        result = await self._session.execute(
            select(
                func.count(MessageModel.id),
                func.count(
                    case(
                        (MessageModel.role == MessageRole.STUDENT, MessageModel.session_id),
                        else_=None,
                    )
                ),
            )
            .select_from(SessionModel)
            .outerjoin(MessageModel, MessageModel.session_id == SessionModel.id)
            .where(SessionModel.owner_id == owner_id)
            .group_by(SessionModel.id)
        )
        rows = result.all()
        return ProgressSessionCounts(
            sessions_completed=sum(bool(student_count) for _, student_count in rows),
            messages=sum(message_count for message_count, _ in rows),
        )

    async def list_for_progress(self, owner_id: str) -> Sequence[PracticeSession]:
        """Compatibilidad para consumidores antiguos; el caso de progreso usa agregados."""
        result = await self._session.execute(
            select(SessionModel)
            .options(selectinload(SessionModel.messages))
            .where(SessionModel.owner_id == owner_id)
        )
        return [to_domain(model) for model in result.scalars()]

    async def get(self, session_id: UUID, owner_id: str) -> PracticeSession | None:
        result = await self._session.execute(
            select(SessionModel)
            .options(selectinload(SessionModel.messages))
            .where(SessionModel.id == session_id, SessionModel.owner_id == owner_id)
        )
        model = result.scalar_one_or_none()
        return to_domain(model) if model is not None else None

    async def save(self, entity: PracticeSession, owner_id: str) -> PracticeSession:
        """Agrega solo mensajes nuevos dentro de una transacción bloqueada."""

        result = await self._session.execute(
            select(SessionModel)
            .options(selectinload(SessionModel.messages))
            .where(SessionModel.id == entity.id, SessionModel.owner_id == owner_id)
            .with_for_update()
        )
        model = result.scalar_one_or_none()
        if model is None:
            raise LookupError("La sesión no existe.")
        model.oral_exercise = to_model(entity).oral_exercise
        known_ids = {message.id for message in model.messages}
        for message in entity.messages:
            if message.id not in known_ids:
                model.messages.append(
                    MessageModel(
                        id=message.id,
                        role=message.role,
                        content=message.content,
                        created_at=message.created_at,
                    )
                )
        await self._session.commit()
        return to_domain(model)
