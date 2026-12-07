import logging
import time
from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse, Response

from tutor.config.settings import get_settings
from tutor.infrastructure.observability import StructuredFormatter
from tutor.presentation.http.errors import (
    http_exception_handler,
    unexpected_error_handler,
    validation_error_handler,
)
from tutor.presentation.http.health import router as health_router
from tutor.presentation.http.interview import router as interview_router
from tutor.presentation.http.messages import router as messages_router
from tutor.presentation.http.practice import router as practice_router
from tutor.presentation.http.progress import router as progress_router
from tutor.presentation.http.sessions import router as sessions_router
from tutor.presentation.http.voice_turns import router as voice_turns_router


def create_app() -> FastAPI:
    """Construye la aplicación y registra sus adaptadores HTTP."""

    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="API del tutor de inglés.",
    )
    origins = [origin.strip() for origin in settings.frontend_origins.split(",") if origin.strip()]
    if origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=[
                "Authorization",
                "Content-Type",
                "Accept",
                "X-Backend-Instance",
            ],
        )
    application.add_exception_handler(RequestValidationError, validation_error_handler)
    application.add_exception_handler(HTTPException, http_exception_handler)
    application.add_exception_handler(Exception, unexpected_error_handler)
    application.include_router(health_router)
    application.include_router(sessions_router)
    application.include_router(voice_turns_router)
    application.include_router(messages_router)
    application.include_router(practice_router)
    application.include_router(interview_router)
    application.include_router(progress_router)

    access_logger = logging.getLogger("tutor.http")
    if not access_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredFormatter())
        access_logger.addHandler(handler)
        access_logger.setLevel(logging.INFO)
        access_logger.propagate = False

    @application.middleware("http")
    async def request_observability(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        raw_request_id = request.headers.get("X-Request-ID", "")
        try:
            request_id = str(UUID(raw_request_id))
        except (ValueError, AttributeError):
            request_id = str(uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        expected_instance = get_settings().instance_id
        requested_instance = request.headers.get("X-Backend-Instance")
        if requested_instance is not None and requested_instance != expected_instance:
            response: Response = JSONResponse(
                status_code=503,
                content={
                    "detail": (
                        "La instancia del backend cambió; se rechazó la solicitud por seguridad."
                    )
                },
            )
            response.headers["X-Request-ID"] = request_id
            access_logger.warning(
                "http.request.rejected_backend_instance",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                },
            )
            return response
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            access_logger.exception(
                "http.request.failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": 500,
                    "duration_ms": duration_ms,
                },
            )
            raise
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        access_logger.info(
            "http.request.completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    return application


app = create_app()
