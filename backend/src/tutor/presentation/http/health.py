from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["operación"])


class HealthResponse(BaseModel):
    status: str


@router.get("/health", response_model=HealthResponse, summary="Verifica que la API está viva")
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/ready", response_model=HealthResponse, summary="Verifica que la API está lista")
async def ready() -> HealthResponse:
    # Las dependencias externas se incorporarán en slices posteriores.
    return HealthResponse(status="ready")
