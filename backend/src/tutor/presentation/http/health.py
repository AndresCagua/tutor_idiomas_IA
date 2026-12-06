from fastapi import APIRouter, Response
from pydantic import BaseModel

from tutor.config.settings import get_settings

router = APIRouter(tags=["operación"])


class HealthResponse(BaseModel):
    status: str


@router.get("/health", response_model=HealthResponse, summary="Verifica que la API está viva")
async def health(response: Response) -> HealthResponse:
    response.headers["X-Backend-Instance"] = get_settings().instance_id
    response.headers["Access-Control-Expose-Headers"] = "X-Backend-Instance"
    return HealthResponse(status="ok")


@router.get("/ready", response_model=HealthResponse, summary="Verifica que la API está lista")
async def ready() -> HealthResponse:
    # Las dependencias externas se incorporarán en slices posteriores.
    return HealthResponse(status="ready")
