"""Entidades de corrección y práctica guiada."""

from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID, uuid4


class ExerciseType(StrEnum):
    VOCABULARY = "vocabulary"
    GRAMMAR = "grammar"


@dataclass(frozen=True, slots=True)
class Correction:
    original: str
    corrected: str
    explanation: str


@dataclass(slots=True)
class Exercise:
    type: ExerciseType
    level: str
    question: str
    expected_answer: str
    explanation: str = ""
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if not self.question.strip() or not self.expected_answer.strip():
            raise ValueError("El ejercicio debe tener una pregunta y una respuesta.")


@dataclass(frozen=True, slots=True)
class ExerciseEvaluation:
    exercise_id: UUID
    answer: str
    is_correct: bool
    feedback: str
    corrected_answer: str | None = None
