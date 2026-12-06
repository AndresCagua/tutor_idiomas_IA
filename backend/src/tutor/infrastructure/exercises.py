"""Almacenamiento temporal de ejercicios generados para el proceso actual."""

from uuid import UUID

from tutor.domain.practice import Exercise


class InMemoryExerciseRepository:
    def __init__(self) -> None:
        self._items: dict[UUID, tuple[str, Exercise]] = {}

    async def add(self, exercise: Exercise, owner_id: str) -> Exercise:
        self._items[exercise.id] = (owner_id, exercise)
        return exercise

    async def get(self, exercise_id: UUID, owner_id: str) -> Exercise | None:
        item = self._items.get(exercise_id)
        if item is None or item[0] != owner_id:
            return None
        return item[1]


exercise_repository = InMemoryExerciseRepository()
