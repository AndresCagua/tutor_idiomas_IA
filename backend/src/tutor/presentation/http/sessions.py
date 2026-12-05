"""Endpoints HTTP para crear y consultar sesiones de práctica."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from tutor.application.use_cases import CreateSession, GetSession, ListSessions
from tutor.domain.entities import MessageRole, PracticeGoal, PracticeSession
from tutor.infrastructure.database import get_session as get_database_session
from tutor.infrastructure.repositories import SqlAlchemySessionRepository

router = APIRouter(prefix="/api/v1/sessions", tags=["sesiones"])


class CreateSessionRequest(BaseModel):
    goal: PracticeGoal
    level: str = Field(min_length=1, max_length=50)


class MessageResponse(BaseModel):
    id: UUID
    role: MessageRole
    content: str
    created_at: datetime


class SessionResponse(BaseModel):
    id: UUID
    goal: PracticeGoal
    level: str
    created_at: datetime
    messages: list[MessageResponse]


async def repository(
    session: AsyncSession = Depends(get_database_session),
) -> SqlAlchemySessionRepository:
    return SqlAlchemySessionRepository(session)


def response(session: PracticeSession) -> SessionResponse:
    # La entidad se mantiene aislada de los schemas públicos de FastAPI.
    return SessionResponse.model_validate(session, from_attributes=True)


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    request: CreateSessionRequest,
    repo: SqlAlchemySessionRepository = Depends(repository),
) -> SessionResponse:
    entity = await CreateSession(repo).execute(request.goal, request.level)
    return response(entity)


@router.get("", response_model=list[SessionResponse])
async def list_sessions(
    limit: int = Query(default=50, ge=1, le=100),
    repo: SqlAlchemySessionRepository = Depends(repository),
) -> list[SessionResponse]:
    entities = await ListSessions(repo).execute(limit)
    return [response(entity) for entity in entities]


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session_endpoint(
    session_id: UUID,
    repo: SqlAlchemySessionRepository = Depends(repository),
) -> SessionResponse:
    entity = await GetSession(repo).execute(session_id)
    if entity is None:
        raise HTTPException(status_code=404, detail="La sesión no existe.")
    return response(entity)
