"""Endpoint HTTP de métricas de progreso."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from tutor.application.progress_use_cases import GetProgress, ProgressMetrics
from tutor.infrastructure.database import get_session as get_database_session
from tutor.infrastructure.exercises import exercise_repository
from tutor.infrastructure.repositories import SqlAlchemySessionRepository
from tutor.presentation.http.auth import AuthenticatedUser, current_user


class ProgressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sessions_completed: int
    messages: int
    corrected_errors: int
    new_words: int
    exercises_attempted: int
    exercises_correct: int


router = APIRouter(prefix="/api/v1/progress", tags=["progreso"])


@router.get("", response_model=ProgressResponse)
async def get_progress(
    user: AuthenticatedUser = Depends(current_user),
    database_session: AsyncSession = Depends(get_database_session),
) -> ProgressResponse:
    metrics = await GetProgress(
        SqlAlchemySessionRepository(database_session), exercise_repository
    ).execute(user.user_id)
    return ProgressResponse.model_validate(metrics, from_attributes=True)


__all__ = ["ProgressMetrics", "ProgressResponse", "get_progress", "router"]
