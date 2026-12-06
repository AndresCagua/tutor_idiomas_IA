import pytest

from tutor.domain.entities import MessageRole, PracticeGoal, PracticeMessage, PracticeSession


def test_session_and_message_apply_domain_rules() -> None:
    session = PracticeSession(goal=PracticeGoal.CONVERSATION, level="B1", owner_id="user-a")
    session.add_message(PracticeMessage(content="Hello", role=MessageRole.STUDENT))

    assert session.goal is PracticeGoal.CONVERSATION
    assert session.messages[0].content == "Hello"


@pytest.mark.parametrize("level", ["", "   "])
def test_session_rejects_empty_level(level: str) -> None:
    with pytest.raises(ValueError, match="nivel"):
        PracticeSession(goal=PracticeGoal.GRAMMAR, level=level, owner_id="user-a")


def test_message_rejects_empty_content() -> None:
    with pytest.raises(ValueError, match="contenido"):
        PracticeMessage(content=" ", role=MessageRole.STUDENT)
