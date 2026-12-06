"""Almacenamiento temporal acotado de ejercicios generados."""

import asyncio
from collections import OrderedDict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from tutor.domain.practice import Exercise, ExerciseEvaluation


class InMemoryExerciseRepository:
    def __init__(self, max_items_per_owner: int = 1_000) -> None:
        self._items: dict[str, OrderedDict[UUID, Exercise]] = {}
        self._evaluations: dict[str, dict[UUID, ExerciseEvaluation]] = {}
        self._locks: dict[UUID, asyncio.Lock] = {}
        self._max_items_per_owner = max_items_per_owner

    async def add(self, exercise: Exercise, owner_id: str) -> Exercise:
        owner_items = self._items.setdefault(owner_id, OrderedDict())
        owner_items[exercise.id] = exercise
        owner_items.move_to_end(exercise.id)
        while len(owner_items) > self._max_items_per_owner:
            owner_items.popitem(last=False)
        return exercise

    async def get(self, exercise_id: UUID, owner_id: str) -> Exercise | None:
        owner_items = self._items.get(owner_id)
        if owner_items is None:
            return None
        exercise = owner_items.get(exercise_id)
        if exercise is not None:
            owner_items.move_to_end(exercise_id)
        return exercise

    async def get_evaluation(
        self, exercise_id: UUID, owner_id: str
    ) -> ExerciseEvaluation | None:
        return self._evaluations.get(owner_id, {}).get(exercise_id)

    async def save_evaluation(
        self, evaluation: ExerciseEvaluation, owner_id: str
    ) -> None:
        self._evaluations.setdefault(owner_id, {})[evaluation.exercise_id] = evaluation

    async def delete(self, exercise_id: UUID, owner_id: str) -> None:
        owner_items = self._items.get(owner_id)
        if owner_items is not None:
            owner_items.pop(exercise_id, None)

    @asynccontextmanager
    async def lock_for(self, exercise_id: UUID) -> AsyncIterator[None]:
        lock = self._locks.setdefault(exercise_id, asyncio.Lock())
        async with lock:
            yield
        if not lock.locked():
            self._locks.pop(exercise_id, None)


exercise_repository = InMemoryExerciseRepository()
