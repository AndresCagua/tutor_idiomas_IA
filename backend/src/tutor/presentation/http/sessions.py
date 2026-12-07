"""Endpoints HTTP para crear y consultar sesiones de práctica."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from tutor.application.use_cases import CreateSession, GetSession, ListSessions
from tutor.domain.entities import MessageRole, PracticeGoal, PracticeSession
from tutor.infrastructure.database import get_session as get_database_session
from tutor.infrastructure.repositories import SqlAlchemySessionRepository
from tutor.presentation.http.auth import AuthenticatedUser, current_user

router = APIRouter(prefix="/api/v1/sessions", tags=["sesiones"])


class CreateSessionRequest(BaseModel):
    goal: PracticeGoal
    level: str = Field(min_length=1, max_length=50)

    @field_validator("level")
    @classmethod
    def reject_blank_level(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("El nivel no puede estar vacío.")
        return value.strip()


class MessageResponse(BaseModel):
    id: UUID
    role: MessageRole
    content: str
    created_at: datetime


class OralExerciseSummaryResponse(BaseModel):
    objective: str
    expected_text: str
    next_step: str
    status: str


class SessionResponse(BaseModel):
    id: UUID
    goal: PracticeGoal
    level: str
    created_at: datetime
    messages: list[MessageResponse]
    oral_exercise: OralExerciseSummaryResponse | None = None


class SessionSummaryResponse(BaseModel):
    id: UUID
    goal: PracticeGoal
    level: str
    created_at: datetime


async def repository(
    session: AsyncSession = Depends(get_database_session),
) -> SqlAlchemySessionRepository:
    return SqlAlchemySessionRepository(session)


def response(session: PracticeSession) -> SessionResponse:
    # La entidad se mantiene aislada de los schemas públicos de FastAPI.
    exercise = session.oral_exercise
    return SessionResponse(
        id=session.id,
        goal=session.goal,
        level=session.level,
        created_at=session.created_at,
        messages=[
            MessageResponse.model_validate(message, from_attributes=True)
            for message in session.messages
        ],
        oral_exercise=(
            OralExerciseSummaryResponse(
                objective=exercise.objective,
                expected_text=exercise.expected_text,
                next_step=exercise.next_step,
                status=exercise.status.value,
            )
            if exercise is not None
            else None
        ),
    )


def summary_response(session: PracticeSession) -> SessionSummaryResponse:
    return SessionSummaryResponse.model_validate(session, from_attributes=True)


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    request: CreateSessionRequest,
    user: AuthenticatedUser = Depends(current_user),
    repo: SqlAlchemySessionRepository = Depends(repository),
) -> SessionResponse:
    entity = await CreateSession(repo).execute(request.goal, request.level, user.user_id)
    return response(entity)


@router.get("", response_model=list[SessionSummaryResponse])
async def list_sessions(
    limit: int = Query(default=50, ge=1, le=100),
    user: AuthenticatedUser = Depends(current_user),
    repo: SqlAlchemySessionRepository = Depends(repository),
) -> list[SessionSummaryResponse]:
    entities = await ListSessions(repo).execute(user.user_id, limit)
    return [summary_response(entity) for entity in entities]


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session_endpoint(
    session_id: UUID,
    user: AuthenticatedUser = Depends(current_user),
    repo: SqlAlchemySessionRepository = Depends(repository),
) -> SessionResponse:
    entity = await GetSession(repo).execute(session_id, user.user_id)
    if entity is None:
        raise HTTPException(status_code=404, detail="La sesión no existe.")
    return response(entity)
