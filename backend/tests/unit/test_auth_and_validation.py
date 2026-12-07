import pytest
from pydantic import ValidationError

from tutor.presentation.http.messages import SendMessageRequest
from tutor.presentation.http.sessions import CreateSessionRequest
from tutor.presentation.http.voice_turns import _normalize_audio_content_type


@pytest.mark.parametrize("level", ["", "   "])
def test_session_schema_rejects_blank_level(level: str) -> None:
    with pytest.raises(ValidationError):
        CreateSessionRequest(goal="conversation", level=level)


@pytest.mark.parametrize("content", ["", "   "])
def test_message_schema_rejects_blank_content(content: str) -> None:
    with pytest.raises(ValidationError):
        SendMessageRequest(content=content)


@pytest.mark.parametrize(
    "content_type, expected",
    [
        ("audio/webm;codecs=opus", "audio/webm"),
        ("audio/ogg; codecs=opus", "audio/ogg"),
        ("audio/mp4", "audio/m4a"),
    ],
)
def test_audio_content_type_accepts_browser_parameters_and_aliases(
    content_type: str, expected: str
) -> None:
    assert _normalize_audio_content_type(content_type) == expected


def test_audio_content_type_rejects_blank_header() -> None:
    assert _normalize_audio_content_type(" ; codecs=opus") is None
