import pytest

from tutor.application.progress_use_cases import GetProgress
from tutor.domain.entities import MessageRole, PracticeGoal, PracticeMessage, PracticeSession
from tutor.domain.practice import ExerciseEvaluation


class SessionReader:
    def __init__(self, sessions):
        self.sessions = sessions

    async def list_for_progress(self, owner_id):
        return [session for session in self.sessions if session.owner_id == owner_id]


class EvaluationReader:
    async def list_evaluations(self, owner_id):
        return [ExerciseEvaluation(None, "answer", True, "ok")] if owner_id == "user-a" else []


@pytest.mark.asyncio
async def test_progress_uses_persisted_messages_and_owner_scoped_evaluations() -> None:
    session = PracticeSession(PracticeGoal.CONVERSATION, "B1", "user-a")
    session.add_message(PracticeMessage("Hello", MessageRole.STUDENT))
    session.add_message(PracticeMessage("Hi", MessageRole.TUTOR))
    other = PracticeSession(PracticeGoal.GRAMMAR, "A2", "user-b")
    other.add_message(PracticeMessage("secret", MessageRole.STUDENT))

    result = await GetProgress(SessionReader([session, other]), EvaluationReader()).execute(
        "user-a"
    )

    assert result.sessions_completed == 1
    assert result.messages == 2
    assert result.exercises_attempted == 1
    assert result.exercises_correct == 1
    assert result.corrected_errors == 0
    assert result.new_words == 0
