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


class Model:
    async def generate_reply(self, prompt: str) -> str:
        assert "technical_interview" in prompt
        return (
            '{"objective":"backend interview",'
            '"expected_text":"I design APIs with FastAPI.",'
            '"next_step":"Read it aloud."}'
        )


class GuidedAnalysis(Analysis):
    async def analyze_guided(
        self,
        audio: bytes,
        content_type: str,
        language: str | None,
        expected_text: str,
    ) -> SpeechAnalysis:
        assert expected_text == "I design APIs with FastAPI."
        return SpeechAnalysis(
            "I design APIs with FastAPI.",
            "Good match; keep the technical terms clear.",
            "Repeat once more, then advance to a related question.",
        )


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
async def test_first_voice_turn_generates_contextual_oral_exercise() -> None:
    repository = Repository()
    repository.session.goal = PracticeGoal.TECHNICAL_INTERVIEW
    result = await ProcessVoiceTurn(
        repository, Analysis(), NoTts(), Model()
    ).execute(repository.session.id, "user-a", b"audio", "audio/webm", "en")

    assert result.oral_exercise is not None
    assert result.oral_exercise.expected_text == "I design APIs with FastAPI."
    assert "Read the following paragraph" in result.tutor_text
    assert "Fluency feedback" in result.tutor_text
    assert "Good pace" in result.tutor_text
    assert repository.session.oral_exercise is not None


@pytest.mark.asyncio
async def test_second_voice_turn_evaluates_and_persists_guided_attempt() -> None:
    repository = Repository()
    repository.session.goal = PracticeGoal.TECHNICAL_INTERVIEW
    first = await ProcessVoiceTurn(
        repository, Analysis(), NoTts(), Model()
    ).execute(repository.session.id, "user-a", b"audio", "audio/webm", "en")
    repository.session.oral_exercise = first.oral_exercise

    result = await ProcessVoiceTurn(
        repository, GuidedAnalysis(), NoTts()
    ).execute(repository.session.id, "user-a", b"audio", "audio/webm", "en")

    assert result.oral_exercise is not None
    assert len(result.oral_exercise.attempts) == 1
    assert result.oral_exercise.attempts[0].transcript == "I design APIs with FastAPI."
    assert "Good match" in result.tutor_text
    assert "related question" in result.oral_exercise.next_step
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
