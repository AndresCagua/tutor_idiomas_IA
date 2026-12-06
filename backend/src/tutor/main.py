from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware

from tutor.config.settings import get_settings
from tutor.presentation.http.errors import (
    http_exception_handler,
    unexpected_error_handler,
    validation_error_handler,
)
from tutor.presentation.http.health import router as health_router
from tutor.presentation.http.messages import router as messages_router
from tutor.presentation.http.practice import router as practice_router
from tutor.presentation.http.sessions import router as sessions_router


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
            allow_headers=["Authorization", "Content-Type", "Accept"],
        )
    application.add_exception_handler(RequestValidationError, validation_error_handler)
    application.add_exception_handler(HTTPException, http_exception_handler)
    application.add_exception_handler(Exception, unexpected_error_handler)
    application.include_router(health_router)
    application.include_router(sessions_router)
    application.include_router(messages_router)
    application.include_router(practice_router)
    return application


app = create_app()
