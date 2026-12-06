import math
from typing import Any, cast

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette import status


async def validation_error_handler(request: Request, exception: Exception) -> JSONResponse:
    """Devuelve errores de entrada sin exponer detalles internos del servidor."""

    del request
    validation_error = cast(RequestValidationError, exception)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "validation_error",
                "message": "La solicitud contiene datos inválidos.",
                "details": _json_compatible(validation_error.errors()),
            }
        },
    )


async def http_exception_handler(request: Request, exception: Exception) -> JSONResponse:
    """Mantiene el contrato de error sin perder estado ni headers HTTP."""

    del request
    http_error = cast(HTTPException, exception)
    return JSONResponse(
        status_code=http_error.status_code,
        headers=http_error.headers,
        content={
            "error": {
                "code": "http_error",
                "message": str(http_error.detail),
            }
        },
    )


async def unexpected_error_handler(request: Request, exception: Exception) -> JSONResponse:
    """Convierte errores inesperados en una respuesta segura y estable."""

    del exception
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        headers={"X-Request-ID": request.state.request_id},
        content={
            "error": {
                "code": "internal_error",
                "message": "Ocurrió un error interno.",
            }
        },
    )


def _json_compatible(value: Any) -> Any:
    """Convierte valores no representables por JSON; NaN e infinitos se vuelven null."""

    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, BaseException):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_compatible(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_compatible(item) for item in value]
    return value
