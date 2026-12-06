"""Conversión entre entidades de dominio y modelos SQL."""

from tutor.domain.entities import PracticeMessage, PracticeSession
from tutor.infrastructure.models import MessageModel, SessionModel


def to_domain(model: SessionModel) -> PracticeSession:
    return PracticeSession(
        id=model.id,
        goal=model.goal,
        level=model.level,
        owner_id=model.owner_id,
        created_at=model.created_at,
        messages=[
            PracticeMessage(
                id=message.id,
                role=message.role,
                content=message.content,
                created_at=message.created_at,
            )
            for message in model.messages
        ],
    )


def to_model(entity: PracticeSession) -> SessionModel:
    return SessionModel(
        id=entity.id,
        goal=entity.goal,
        level=entity.level,
        owner_id=entity.owner_id,
        created_at=entity.created_at,
        messages=[
            MessageModel(
                id=message.id,
                role=message.role,
                content=message.content,
                created_at=message.created_at,
            )
            for message in entity.messages
        ],
    )
