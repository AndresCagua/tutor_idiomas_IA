from uuid import UUID

import pytest

from tutor.application.speech_ports import SpeechAnalysis
from tutor.application.voice_turn_use_cases import ProcessVoiceTurn
from tutor.domain.entities import PracticeGoal, PracticeSession


class Repository:
    def __init__(self) -> None:
        self.session = PracticeSession(PracticeGoal.CONVERSATION, "B1", "user-a")
        self.saved = False

    async def get(self, session_id: UUID, owner_id: str):
        if session_id == self.session.id and owner_id == self.session.owner_id:
            return self.session
        return None

    async def save(self, session, owner_id: str):
        self.saved = True
        return session


class Analysis:
    async def analyze(
        self, audio: bytes, content_type: str, language: str | None
    ) -> SpeechAnalysis:
        assert audio == b"audio"
        assert content_type == "audio/webm"
        return SpeechAnalysis("I speak", "Good pace; keep practicing articles.")


class NoTts:
    async def synthesize(self, text: str):
        return None


class FailingTts:
    async def synthesize(self, text: str):
        raise RuntimeError("provider unavailable")


@pytest.mark.asyncio
async def test_voice_turn_persists_text_only_and_uses_text_fallback() -> None:
    repository = Repository()
    result = await ProcessVoiceTurn(repository, Analysis(), NoTts()).execute(
        repository.session.id, "user-a", b"audio", "audio/webm", "en"
    )

    assert result.audio is None
    assert result.transcript == "I speak"
    assert "Good pace" in result.tutor_text
    assert [message.content for message in repository.session.messages] == [
        "I speak",
        result.tutor_text,
    ]
    assert b"audio" not in b"".join(
        message.content.encode() for message in repository.session.messages
    )
    assert repository.saved


@pytest.mark.asyncio
async def test_voice_turn_uses_text_fallback_when_tts_fails() -> None:
    repository = Repository()
    result = await ProcessVoiceTurn(repository, Analysis(), FailingTts()).execute(
        repository.session.id, "user-a", b"audio", "audio/webm", None
    )

    assert result.audio is None
    assert result.tutor_text
    assert repository.saved


@pytest.mark.asyncio
async def test_voice_turn_enforces_session_isolation() -> None:
    repository = Repository()
    with pytest.raises(LookupError):
        await ProcessVoiceTurn(repository, Analysis(), NoTts()).execute(
            repository.session.id, "other-user", b"audio", "audio/webm", None
        )
