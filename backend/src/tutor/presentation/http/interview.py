"""Endpoints HTTP de práctica de entrevistas técnicas."""

from collections.abc import AsyncGenerator
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from tutor.application.gateways import LanguageModelGateway
from tutor.application.interview_use_cases import EvaluateInterviewAnswer, GenerateInterviewScenario
from tutor.application.practice_use_cases import InvalidModelOutput
from tutor.config.settings import get_settings
from tutor.domain.interview import MAX_INTERVIEW_TEXT
from tutor.infrastructure.exercises import MAX_PENDING_INTERVIEWS_PER_OWNER, exercise_repository
from tutor.infrastructure.gemini.gateway import GeminiGateway
from tutor.presentation.http.auth import AuthenticatedUser, current_user


class InterviewScenarioRequest(BaseModel):
    role: str = Field(min_length=1, max_length=50)
    level: str = Field(min_length=1, max_length=50)

    @field_validator("role", "level")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("El campo no puede estar vacío.")
        return value.strip()


class InterviewScenarioResponse(BaseModel):
    id: UUID
    role: str
    level: str
    title: str
    prompt: str
    checklist: list[str]


class InterviewAnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=MAX_INTERVIEW_TEXT)

    @field_validator("answer")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("La respuesta no puede estar vacía.")
        return value.strip()


class InterviewEvaluationResponse(BaseModel):
    scenario_id: UUID
    answer: str
    score: int
    feedback: str
    checklist_results: list[bool]


async def gateway() -> AsyncGenerator[LanguageModelGateway, None]:
    adapter = GeminiGateway(get_settings())
    try:
        yield adapter
    finally:
        await adapter.close()


router = APIRouter(prefix="/api/v1/interviews", tags=["entrevistas técnicas"])


@router.get("/scenarios", response_model=list[InterviewScenarioResponse])
async def list_scenarios(
    user: AuthenticatedUser = Depends(current_user),
) -> list[InterviewScenarioResponse]:
    scenarios = await exercise_repository.list_interviews(user.user_id)
    return [
        InterviewScenarioResponse.model_validate(item, from_attributes=True)
        for item in scenarios
    ]


@router.delete("/scenarios/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
async def abandon_scenario(
    scenario_id: UUID,
    user: AuthenticatedUser = Depends(current_user),
) -> None:
    async with exercise_repository.lock_for(scenario_id):
        scenario = await exercise_repository.get_interview(scenario_id, user.user_id)
        if scenario is None:
            raise HTTPException(status_code=404, detail="El escenario no existe.")
        await exercise_repository.delete_interview(scenario_id, user.user_id)


@router.post(
    "/scenarios",
    response_model=InterviewScenarioResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_scenario(
    request: InterviewScenarioRequest,
    user: AuthenticatedUser = Depends(current_user),
    language_model: LanguageModelGateway = Depends(gateway),
) -> InterviewScenarioResponse:
    async with exercise_repository.lock_for_owner(user.user_id):
        if (
            await exercise_repository.pending_interviews(user.user_id)
            >= MAX_PENDING_INTERVIEWS_PER_OWNER
        ):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Ya tienes el límite de escenarios pendientes.",
            )
        try:
            scenario = await GenerateInterviewScenario(language_model).execute(
                request.role, request.level
            )
        except InvalidModelOutput as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        await exercise_repository.add_interview(scenario, user.user_id)
        return InterviewScenarioResponse.model_validate(scenario, from_attributes=True)


@router.post("/scenarios/{scenario_id}/answers", response_model=InterviewEvaluationResponse)
async def evaluate_scenario(
    scenario_id: UUID,
    request: InterviewAnswerRequest,
    user: AuthenticatedUser = Depends(current_user),
    language_model: LanguageModelGateway = Depends(gateway),
) -> InterviewEvaluationResponse:
    async with exercise_repository.lock_for(scenario_id):
        previous = await exercise_repository.get_interview_evaluation(scenario_id, user.user_id)
        if previous is not None:
            return InterviewEvaluationResponse.model_validate(previous, from_attributes=True)
        scenario = await exercise_repository.get_interview(scenario_id, user.user_id)
        if scenario is None:
            raise HTTPException(status_code=404, detail="El escenario no existe.")
        try:
            evaluation = await EvaluateInterviewAnswer(language_model).execute(
                scenario, request.answer
            )
        except InvalidModelOutput as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        await exercise_repository.save_interview_evaluation(evaluation, user.user_id)
        await exercise_repository.delete_interview(scenario_id, user.user_id)
        return InterviewEvaluationResponse.model_validate(evaluation, from_attributes=True)
