"""Entidades y reglas del dominio de práctica."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4


class PracticeGoal(StrEnum):
    """Objetivos disponibles para una sesión."""

    CONVERSATION = "conversation"
    TECHNICAL_INTERVIEW = "technical_interview"
    GRAMMAR = "grammar"
    VOCABULARY = "vocabulary"


class MessageRole(StrEnum):
    """Roles de los mensajes persistidos."""

    STUDENT = "student"
    TUTOR = "tutor"


class OralExerciseStatus(StrEnum):
    """Estado del ejercicio oral guiado."""

    ACTIVE = "active"
    COMPLETED = "completed"


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, slots=True)
class PracticeMessage:
    """Mensaje de una sesión, validado antes de persistirse."""

    content: str
    role: MessageRole
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise ValueError("El contenido del mensaje no puede estar vacío.")
        if len(self.content) > 10_000:
            raise ValueError("El contenido del mensaje no puede superar 10000 caracteres.")


@dataclass(frozen=True, slots=True)
class OralAttempt:
    """Intento textual de pronunciación, sin almacenar audio crudo."""

    transcript: str
    feedback: str
    next_step: str
    created_at: datetime = field(default_factory=_now)


@dataclass(slots=True)
class OralExercise:
    """Ejercicio contextual que guía los turnos de voz posteriores."""

    objective: str
    expected_text: str
    next_step: str
    status: OralExerciseStatus = OralExerciseStatus.ACTIVE
    attempts: list[OralAttempt] = field(default_factory=list)

    def add_attempt(self, attempt: OralAttempt) -> None:
        self.attempts.append(attempt)


@dataclass(slots=True)
class PracticeSession:
    """Sesión de práctica independiente de cualquier mecanismo de persistencia."""

    goal: PracticeGoal
    level: str
    owner_id: str
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=_now)
    messages: list[PracticeMessage] = field(default_factory=list)
    oral_exercise: OralExercise | None = None

    def __post_init__(self) -> None:
        if not self.owner_id.strip():
            raise ValueError("El propietario no puede estar vacío.")
        if len(self.owner_id) > 100:
            raise ValueError("El propietario no puede superar 100 caracteres.")
        if not self.level.strip():
            raise ValueError("El nivel no puede estar vacío.")
        if len(self.level) > 50:
            raise ValueError("El nivel no puede superar 50 caracteres.")

    def add_message(self, message: PracticeMessage) -> None:
        """Agrega un mensaje respetando las reglas de la sesión."""

        self.messages.append(message)
