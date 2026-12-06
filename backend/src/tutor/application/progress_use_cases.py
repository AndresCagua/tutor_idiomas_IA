"""Caso de uso para calcular métricas de práctica sin exponer contenido privado."""

from dataclasses import dataclass
from typing import Protocol

from tutor.application.ports import SessionRepository
from tutor.domain.entities import MessageRole
from tutor.domain.practice import ExerciseEvaluation


class ExerciseEvaluationReader(Protocol):
    async def list_evaluations(self, owner_id: str) -> list[ExerciseEvaluation]: ...


@dataclass(frozen=True, slots=True)
class ProgressSessionCounts:
    sessions_completed: int
    messages: int


@dataclass(frozen=True, slots=True)
class ProgressMetrics:
    sessions_completed: int
    messages: int
    corrected_errors: int
    new_words: int
    exercises_attempted: int
    exercises_correct: int


class GetProgress:
    """Calcula progreso exclusivamente con datos del propietario autenticado."""

    def __init__(
        self,
        sessions: SessionRepository,
        evaluations: ExerciseEvaluationReader,
    ) -> None:
        self._sessions = sessions
        self._evaluations = evaluations

    async def execute(self, owner_id: str) -> ProgressMetrics:
        get_counts = getattr(self._sessions, "get_progress_counts", None)
        if get_counts is not None:
            session_counts = await get_counts(owner_id)
            sessions_completed = session_counts.sessions_completed
            messages = session_counts.messages
        else:
            sessions = await self._sessions.list_for_progress(owner_id)
            # No existe un estado de cierre en el MVP: una sesión con interacción
            # del estudiante se considera completada.
            sessions_completed = sum(
                any(message.role == MessageRole.STUDENT for message in session.messages)
                for session in sessions
            )
            messages = sum(len(session.messages) for session in sessions)
        exercise_evaluations = await self._evaluations.list_evaluations(owner_id)
        return ProgressMetrics(
            sessions_completed=sessions_completed,
            messages=messages,
            # Las correcciones de mensajes no se persisten todavía; no inventamos
            # una métrica a partir del texto ni exponemos prompts.
            corrected_errors=0,
            new_words=0,
            exercises_attempted=len(exercise_evaluations),
            exercises_correct=sum(item.is_correct for item in exercise_evaluations),
        )
