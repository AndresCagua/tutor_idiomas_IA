import pytest
from pydantic import ValidationError

from tutor.presentation.http.messages import SendMessageRequest
from tutor.presentation.http.sessions import CreateSessionRequest


@pytest.mark.parametrize("level", ["", "   "])
def test_session_schema_rejects_blank_level(level: str) -> None:
    with pytest.raises(ValidationError):
        CreateSessionRequest(goal="conversation", level=level)


@pytest.mark.parametrize("content", ["", "   "])
def test_message_schema_rejects_blank_content(content: str) -> None:
    with pytest.raises(ValidationError):
        SendMessageRequest(content=content)
