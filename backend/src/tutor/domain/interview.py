"""Entidades para práctica de entrevistas técnicas."""

from dataclasses import dataclass, field
from uuid import UUID, uuid4

MAX_INTERVIEW_TEXT = 4_000
MAX_INTERVIEW_CHECKLIST_ITEMS = 8
MAX_INTERVIEW_CHECKLIST_TEXT = 300


@dataclass(slots=True)
class InterviewScenario:
    """Escenario autocontenido que puede resolverse sin exponer datos internos."""

    role: str
    level: str
    title: str
    prompt: str
    checklist: list[str]
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        self.role = self._bounded(self.role, "El rol")
        self.level = self._bounded(self.level, "El nivel", 50)
        self.title = self._bounded(self.title, "El título")
        self.prompt = self._bounded(self.prompt, "La consigna")
        if not self.checklist or len(self.checklist) > MAX_INTERVIEW_CHECKLIST_ITEMS:
            raise ValueError("El checklist del escenario no es válido.")
        self.checklist = [
            self._bounded(item, "El criterio", MAX_INTERVIEW_CHECKLIST_TEXT)
            for item in self.checklist
        ]

    @staticmethod
    def _bounded(value: str, label: str, limit: int = MAX_INTERVIEW_TEXT) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
            raise ValueError(f"{label} no es válido.")
        return value.strip()


@dataclass(frozen=True, slots=True)
class InterviewEvaluation:
    scenario_id: UUID
    answer: str
    score: int
    feedback: str
    checklist_results: list[bool]

    def __post_init__(self) -> None:
        if (
            not 0 <= self.score <= 100
            or not self.answer.strip()
            or len(self.answer) > MAX_INTERVIEW_TEXT
        ):
            raise ValueError("La evaluación de entrevista no es válida.")
        if not self.feedback.strip() or len(self.feedback) > MAX_INTERVIEW_TEXT:
            raise ValueError("La evaluación de entrevista no es válida.")
        if not self.checklist_results:
            raise ValueError("La evaluación de entrevista no es válida.")
