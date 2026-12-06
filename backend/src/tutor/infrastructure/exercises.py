"""Almacenamiento temporal acotado de ejercicios generados."""

import asyncio
from collections import OrderedDict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from tutor.domain.interview import InterviewEvaluation, InterviewScenario
from tutor.domain.practice import Exercise, ExerciseEvaluation

MAX_PENDING_INTERVIEWS_PER_OWNER = 20


class InMemoryExerciseRepository:
    def __init__(self, max_items_per_owner: int = 1_000) -> None:
        self._items: dict[str, OrderedDict[UUID, Exercise]] = {}
        self._evaluations: dict[str, OrderedDict[UUID, ExerciseEvaluation]] = {}
        self._interviews: dict[str, OrderedDict[UUID, InterviewScenario]] = {}
        self._interview_evaluations: dict[str, OrderedDict[UUID, InterviewEvaluation]] = {}
        self._locks: dict[UUID, asyncio.Lock] = {}
        self._lock_users: dict[UUID, int] = {}
        self._owner_locks: dict[str, asyncio.Lock] = {}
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

    async def list_evaluations(self, owner_id: str) -> list[ExerciseEvaluation]:
        evaluations = self._evaluations.get(owner_id)
        return list(evaluations.values()) if evaluations is not None else []

    async def get_evaluation(
        self, exercise_id: UUID, owner_id: str
    ) -> ExerciseEvaluation | None:
        evaluations = self._evaluations.get(owner_id)
        if evaluations is None:
            return None
        evaluation = evaluations.get(exercise_id)
        if evaluation is not None:
            evaluations.move_to_end(exercise_id)
        return evaluation

    async def save_evaluation(
        self, evaluation: ExerciseEvaluation, owner_id: str
    ) -> None:
        evaluations = self._evaluations.setdefault(owner_id, OrderedDict())
        evaluations[evaluation.exercise_id] = evaluation
        evaluations.move_to_end(evaluation.exercise_id)
        while len(evaluations) > self._max_items_per_owner:
            evaluations.popitem(last=False)

    async def pending_interviews(self, owner_id: str) -> int:
        items = self._interviews.get(owner_id)
        return len(items) if items is not None else 0

    async def add_interview(self, scenario: InterviewScenario, owner_id: str) -> InterviewScenario:
        items = self._interviews.setdefault(owner_id, OrderedDict())
        items[scenario.id] = scenario
        items.move_to_end(scenario.id)
        while len(items) > MAX_PENDING_INTERVIEWS_PER_OWNER:
            items.popitem(last=False)
        return scenario

    async def list_interviews(self, owner_id: str) -> list[InterviewScenario]:
        items = self._interviews.get(owner_id)
        return list(items.values()) if items is not None else []

    async def get_interview(self, scenario_id: UUID, owner_id: str) -> InterviewScenario | None:
        items = self._interviews.get(owner_id)
        if items is None:
            return None
        scenario = items.get(scenario_id)
        if scenario is not None:
            items.move_to_end(scenario_id)
        return scenario

    async def get_interview_evaluation(
        self, scenario_id: UUID, owner_id: str
    ) -> InterviewEvaluation | None:
        evaluations = self._interview_evaluations.get(owner_id)
        return evaluations.get(scenario_id) if evaluations is not None else None

    async def save_interview_evaluation(
        self, evaluation: InterviewEvaluation, owner_id: str
    ) -> None:
        evaluations = self._interview_evaluations.setdefault(owner_id, OrderedDict())
        evaluations[evaluation.scenario_id] = evaluation
        evaluations.move_to_end(evaluation.scenario_id)
        while len(evaluations) > self._max_items_per_owner:
            evaluations.popitem(last=False)

    async def delete_interview(self, scenario_id: UUID, owner_id: str) -> None:
        items = self._interviews.get(owner_id)
        if items is not None:
            items.pop(scenario_id, None)

    async def delete(self, exercise_id: UUID, owner_id: str) -> None:
        owner_items = self._items.get(owner_id)
        if owner_items is not None:
            owner_items.pop(exercise_id, None)

    @asynccontextmanager
    async def lock_for_owner(self, owner_id: str) -> AsyncIterator[None]:
        lock = self._owner_locks.setdefault(owner_id, asyncio.Lock())
        async with lock:
            yield

    @asynccontextmanager
    async def lock_for(self, exercise_id: UUID) -> AsyncIterator[None]:
        lock = self._locks.setdefault(exercise_id, asyncio.Lock())
        self._lock_users[exercise_id] = self._lock_users.get(exercise_id, 0) + 1
        try:
            async with lock:
                yield
        finally:
            users = self._lock_users[exercise_id] - 1
            if users == 0:
                self._lock_users.pop(exercise_id, None)
                self._locks.pop(exercise_id, None)
            else:
                self._lock_users[exercise_id] = users


exercise_repository = InMemoryExerciseRepository()
