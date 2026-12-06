from uuid import UUID

import pytest

from tutor.application.message_use_cases import SendMessage
from tutor.domain.entities import PracticeGoal, PracticeSession


class InMemoryRepository:
    def __init__(self, session: PracticeSession) -> None:
        self.session = session
        self.saved_snapshots: list[list[str]] = []

    async def get(self, session_id: UUID, owner_id: str) -> PracticeSession | None:
        if self.session.id == session_id and self.session.owner_id == owner_id:
            return self.session
        return None

    async def save(self, session: PracticeSession, owner_id: str) -> PracticeSession:
        assert owner_id == session.owner_id
        self.saved_snapshots.append([message.content for message in session.messages])
        self.session = session
        return session


class FakeGateway:
    def __init__(self) -> None:
        self.prompt = ""

    async def generate_reply(self, prompt: str) -> str:
        self.prompt = prompt
        return "Keep practicing!"


@pytest.mark.asyncio
async def test_send_message_persists_student_and_tutor_messages() -> None:
    session = PracticeSession(goal=PracticeGoal.CONVERSATION, level="B1", owner_id="user-a")
    repository = InMemoryRepository(session)
    gateway = FakeGateway()

    result = await SendMessage(repository, gateway).execute(session.id, "I enjoy coding.", "user-a")

    assert [message.content for message in result.messages] == [
        "I enjoy coding.",
        "Keep practicing!",
    ]
    assert repository.saved_snapshots == [["I enjoy coding.", "Keep practicing!"]]
    assert "I enjoy coding." in gateway.prompt


@pytest.mark.asyncio
async def test_send_message_rejects_unknown_session() -> None:
    session = PracticeSession(goal=PracticeGoal.CONVERSATION, level="B1", owner_id="user-a")

    with pytest.raises(LookupError, match="no existe"):
        await SendMessage(InMemoryRepository(session), FakeGateway()).execute(
            UUID(int=0), "Hello", "user-a"
        )
