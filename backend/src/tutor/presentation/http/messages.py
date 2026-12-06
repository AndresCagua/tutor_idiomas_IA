"""Endpoint HTTP para enviar mensajes al tutor."""

from collections.abc import AsyncGenerator
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from tutor.application.gateways import LanguageModelGateway
from tutor.application.message_use_cases import SendMessage
from tutor.config.settings import get_settings
from tutor.domain.entities import MessageRole
from tutor.infrastructure.database import get_session as get_database_session
from tutor.infrastructure.gemini.gateway import GeminiGateway
from tutor.infrastructure.repositories import SqlAlchemySessionRepository
from tutor.presentation.http.auth import AuthenticatedUser, current_user
from tutor.presentation.http.sessions import SessionResponse, response

router = APIRouter(prefix="/api/v1/sessions", tags=["mensajes"])


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=10_000)

    @field_validator("content")
    @classmethod
    def reject_blank_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("El contenido no puede estar vacío.")
        return value.strip()


async def gateway() -> AsyncGenerator[LanguageModelGateway, None]:
    adapter = GeminiGateway(get_settings())
    try:
        yield adapter
    finally:
        await adapter.close()


@router.post(
    "/{session_id}/messages",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
)
async def send_message(
    session_id: UUID,
    request: SendMessageRequest,
    user: AuthenticatedUser = Depends(current_user),
    database_session: AsyncSession = Depends(get_database_session),
    language_model: LanguageModelGateway = Depends(gateway),
) -> SessionResponse:
    repository = SqlAlchemySessionRepository(database_session)
    try:
        session = await SendMessage(repository, language_model).execute(
            session_id, request.content, user.user_id
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return response(session)


__all__ = ["MessageRole", "send_message"]
