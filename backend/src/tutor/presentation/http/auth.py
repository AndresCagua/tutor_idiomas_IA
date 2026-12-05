"""Autenticación por tokens configurados para el entorno local."""

from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from tutor.config.settings import get_settings

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    user_id: str


def _configured_tokens() -> dict[str, str]:
    raw_tokens = get_settings().access_tokens
    result: dict[str, str] = {}
    for item in raw_tokens.split(","):
        if not item.strip() or "=" not in item:
            continue
        token, user_id = item.split("=", maxsplit=1)
        if token.strip() and user_id.strip():
            result[token.strip()] = user_id.strip()
    return result


async def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> AuthenticatedUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticación requerida.",
        )
    user_id = _configured_tokens().get(credentials.credentials)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido.")
    return AuthenticatedUser(user_id=user_id)
