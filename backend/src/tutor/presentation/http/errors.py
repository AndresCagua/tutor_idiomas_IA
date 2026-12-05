from typing import cast

from fastapi import Request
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
                "details": validation_error.errors(),
            }
        },
    )


async def unexpected_error_handler(request: Request, exception: Exception) -> JSONResponse:
    """Convierte errores inesperados en una respuesta segura y estable."""

    del request, exception
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "internal_error",
                "message": "Ocurrió un error interno.",
            }
        },
    )
