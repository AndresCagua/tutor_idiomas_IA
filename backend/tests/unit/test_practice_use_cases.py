from uuid import UUID

import pytest

from tutor.application.practice_use_cases import (
    CorrectLastMessage,
    EvaluateAnswer,
    GenerateExercise,
    InvalidModelOutput,
)
from tutor.domain.entities import MessageRole, PracticeGoal, PracticeMessage, PracticeSession
from tutor.domain.practice import ExerciseType


class Repository:
    def __init__(self, session: PracticeSession) -> None:
        self.session = session

    async def get(self, session_id: UUID, owner_id: str):
        if self.session.id == session_id and self.session.owner_id == owner_id:
            return self.session
        return None


class FakeGateway:
    def __init__(self, response: str) -> None:
        self.response = response
        self.prompt = ""

    async def generate_reply(self, prompt: str) -> str:
        self.prompt = prompt
        return self.response


@pytest.mark.asyncio
async def test_corrects_last_student_message_without_persisting() -> None:
    session = PracticeSession(PracticeGoal.CONVERSATION, "B1", "user")
    session.add_message(PracticeMessage("She go yesterday", MessageRole.STUDENT))
    session.add_message(PracticeMessage("Tell me more", MessageRole.TUTOR))
    gateway = FakeGateway('{"corrected":"She went yesterday","explanation":"Use past tense."}')

    result = await CorrectLastMessage(Repository(session), gateway).execute(session.id, "user")

    assert result.corrected == "She went yesterday"
    assert len(session.messages) == 2
    assert "Learner text delimiter START" in gateway.prompt


@pytest.mark.asyncio
async def test_invalid_model_output_is_safe() -> None:
    session = PracticeSession(PracticeGoal.CONVERSATION, "B1", "user")
    session.add_message(PracticeMessage("Hello", MessageRole.STUDENT))

    with pytest.raises(InvalidModelOutput, match="respuesta inválida"):
        await CorrectLastMessage(Repository(session), FakeGateway("not json")).execute(
            session.id, "user"
        )


@pytest.mark.asyncio
async def test_generates_and_evaluates_exercise() -> None:
    generator = FakeGateway(
        '{"question":"Choose the past tense of go.","expected_answer":"went",'
        '"explanation":"Go is irregular."}'
    )
    exercise = await GenerateExercise(generator).execute(ExerciseType.GRAMMAR, "A2")
    evaluator = FakeGateway('{"is_correct":true,"feedback":"Good job."}')

    result = await EvaluateAnswer(evaluator).execute(exercise, "went")

    assert exercise.type == ExerciseType.GRAMMAR
    assert result.is_correct is True
    assert result.exercise_id == exercise.id
    assert "Student answer START" in evaluator.prompt
