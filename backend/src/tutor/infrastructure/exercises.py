"""Almacenamiento temporal acotado de ejercicios generados."""

from collections import OrderedDict
from uuid import UUID

from tutor.domain.practice import Exercise


class InMemoryExerciseRepository:
    def __init__(self, max_items: int = 1_000) -> None:
        self._items: OrderedDict[UUID, tuple[str, Exercise]] = OrderedDict()
        self._max_items = max_items

    async def add(self, exercise: Exercise, owner_id: str) -> Exercise:
        self._items[exercise.id] = (owner_id, exercise)
        self._items.move_to_end(exercise.id)
        while len(self._items) > self._max_items:
            self._items.popitem(last=False)
        return exercise

    async def get(self, exercise_id: UUID, owner_id: str) -> Exercise | None:
        item = self._items.get(exercise_id)
        if item is None or item[0] != owner_id:
            return None
        self._items.move_to_end(exercise_id)
        return item[1]

    async def delete(self, exercise_id: UUID, owner_id: str) -> None:
        item = self._items.get(exercise_id)
        if item is not None and item[0] == owner_id:
            del self._items[exercise_id]


exercise_repository = InMemoryExerciseRepository()
