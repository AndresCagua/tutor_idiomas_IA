"""Endpoints HTTP de correcciones y ejercicios."""

from collections.abc import AsyncGenerator
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from tutor.application.gateways import LanguageModelGateway
from tutor.application.practice_use_cases import (
    CorrectLastMessage,
    EvaluateAnswer,
    GenerateExercise,
    InvalidModelOutput,
)
from tutor.config.settings import get_settings
from tutor.domain.practice import Exercise, ExerciseEvaluation, ExerciseType
from tutor.infrastructure.database import get_session as get_database_session
from tutor.infrastructure.exercises import exercise_repository
from tutor.infrastructure.gemini.gateway import GeminiGateway
from tutor.infrastructure.repositories import SqlAlchemySessionRepository
from tutor.presentation.http.auth import AuthenticatedUser, current_user


class CorrectionResponse(BaseModel):
    original: str
    corrected: str
    explanation: str


class ExerciseRequest(BaseModel):
    type: ExerciseType
    level: str = Field(min_length=1, max_length=50)

    @field_validator("level")
    @classmethod
    def reject_blank_level(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("El nivel no puede estar vacío.")
        return value.strip()


class ExerciseResponse(BaseModel):
    id: UUID
    type: ExerciseType
    level: str
    question: str
    explanation: str


class AnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=10_000)

    @field_validator("answer")
    @classmethod
    def reject_blank_answer(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("La respuesta no puede estar vacía.")
        return value.strip()


class EvaluationResponse(BaseModel):
    exercise_id: UUID
    answer: str
    is_correct: bool
    feedback: str
    corrected_answer: str | None = None


async def gateway() -> AsyncGenerator[LanguageModelGateway, None]:
    adapter = GeminiGateway(get_settings())
    try:
        yield adapter
    finally:
        await adapter.close()


def exercise_response(exercise: Exercise) -> ExerciseResponse:
    return ExerciseResponse.model_validate(exercise, from_attributes=True)


def evaluation_response(evaluation: ExerciseEvaluation) -> EvaluationResponse:
    return EvaluationResponse.model_validate(evaluation, from_attributes=True)


router = APIRouter(prefix="/api/v1", tags=["práctica"])


@router.post("/sessions/{session_id}/corrections", response_model=CorrectionResponse)
async def correct_last_message(
    session_id: UUID,
    user: AuthenticatedUser = Depends(current_user),
    database_session: AsyncSession = Depends(get_database_session),
    language_model: LanguageModelGateway = Depends(gateway),
) -> CorrectionResponse:
    try:
        result = await CorrectLastMessage(
            SqlAlchemySessionRepository(database_session), language_model
        ).execute(session_id, user.user_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidModelOutput as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return CorrectionResponse.model_validate(result, from_attributes=True)


@router.post("/exercises", response_model=ExerciseResponse, status_code=status.HTTP_201_CREATED)
async def generate_exercise(
    request: ExerciseRequest,
    user: AuthenticatedUser = Depends(current_user),
    language_model: LanguageModelGateway = Depends(gateway),
) -> ExerciseResponse:
    try:
        exercise = await GenerateExercise(language_model).execute(
            request.type, request.level.strip()
        )
    except InvalidModelOutput as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    await exercise_repository.add(exercise, user.user_id)
    return exercise_response(exercise)


@router.post("/exercises/{exercise_id}/answers", response_model=EvaluationResponse)
async def evaluate_answer(
    exercise_id: UUID,
    request: AnswerRequest,
    user: AuthenticatedUser = Depends(current_user),
    language_model: LanguageModelGateway = Depends(gateway),
) -> EvaluationResponse:
    previous = await exercise_repository.get_evaluation(exercise_id, user.user_id)
    if previous is None and await exercise_repository.get(exercise_id, user.user_id) is None:
        raise HTTPException(status_code=404, detail="El ejercicio no existe.")
    async with exercise_repository.lock_for(exercise_id):
        previous = await exercise_repository.get_evaluation(exercise_id, user.user_id)
        if previous is not None:
            return evaluation_response(previous)
        exercise = await exercise_repository.get(exercise_id, user.user_id)
        if exercise is None:
            raise HTTPException(status_code=404, detail="El ejercicio no existe.")
        try:
            result = await EvaluateAnswer(language_model).execute(
                exercise, request.answer.strip()
            )
        except InvalidModelOutput as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        await exercise_repository.save_evaluation(result, user.user_id)
        await exercise_repository.delete(exercise_id, user.user_id)
        return evaluation_response(result)
