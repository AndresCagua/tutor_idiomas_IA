"""Conversión entre entidades de dominio y modelos SQL."""

from datetime import datetime
from typing import Any

from tutor.domain.entities import (
    OralAttempt,
    OralExercise,
    OralExerciseStatus,
    PracticeMessage,
    PracticeSession,
)
from tutor.infrastructure.models import MessageModel, SessionModel


def _oral_exercise_to_domain(data: dict[str, Any] | None) -> OralExercise | None:
    if data is None:
        return None
    return OralExercise(
        objective=str(data["objective"]),
        expected_text=str(data["expected_text"]),
        next_step=str(data["next_step"]),
        status=OralExerciseStatus(str(data["status"])),
        attempts=[
            OralAttempt(
                transcript=str(item["transcript"]),
                feedback=str(item["feedback"]),
                next_step=str(item["next_step"]),
                created_at=datetime.fromisoformat(item["created_at"]),
            )
            for item in data.get("attempts", [])
        ],
    )


def _oral_exercise_to_model(exercise: OralExercise | None) -> dict[str, Any] | None:
    if exercise is None:
        return None
    return {
        "objective": exercise.objective,
        "expected_text": exercise.expected_text,
        "next_step": exercise.next_step,
        "status": exercise.status.value,
        "attempts": [
            {
                "transcript": attempt.transcript,
                "feedback": attempt.feedback,
                "next_step": attempt.next_step,
                "created_at": attempt.created_at.isoformat(),
            }
            for attempt in exercise.attempts
        ],
    }


def to_domain(model: SessionModel) -> PracticeSession:
    return PracticeSession(
        id=model.id,
        goal=model.goal,
        level=model.level,
        owner_id=model.owner_id,
        created_at=model.created_at,
        oral_exercise=_oral_exercise_to_domain(model.oral_exercise),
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
        oral_exercise=_oral_exercise_to_model(entity.oral_exercise),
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
