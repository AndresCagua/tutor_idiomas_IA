#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if ((BASH_VERSINFO[0] < 4)); then
  echo "Se requiere Bash 4 o superior para administrar el lock del ciclo de vida." >&2
  exit 1
fi
command -v flock >/dev/null 2>&1 || {
  echo "Se requiere flock para administrar el lock del ciclo de vida." >&2
  exit 1
}

LIFECYCLE_LOCK=".runtime.lock"
exec 9>"$LIFECYCLE_LOCK"
if ! flock -n 9; then
  echo "Ya hay otra operación de inicio o detención en ejecución." >&2
  exit 1
fi
trap 'flock -u 9 || true; exec 9>&-' EXIT

RUNTIME_ENV_FILE=".runtime.env"
if [ ! -f "$RUNTIME_ENV_FILE" ]; then
  echo "No se encontró ${RUNTIME_ENV_FILE}; no se puede verificar ni detener el entorno de forma segura." >&2
  exit 1
fi

read_runtime_value() {
  awk -F= -v key="$1" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$RUNTIME_ENV_FILE"
}

compose_project_name="$(read_runtime_value COMPOSE_PROJECT_NAME)"
saved_context="$(read_runtime_value DOCKER_CONTEXT_NAME)"
saved_endpoint="$(read_runtime_value DOCKER_ENDPOINT)"
current_context="$(docker context show)"
current_endpoint="$(docker context inspect --format '{{.Endpoints.docker.Host}}' "$current_context")"
if [ -z "$compose_project_name" ]; then
  echo "${RUNTIME_ENV_FILE} no contiene el proyecto Compose; no se elimina para permitir recuperación manual." >&2
  exit 1
fi

# Los archivos legacy no registraban el daemon; solo se limpian contra el contexto actual.
if [ -z "$saved_context" ] || [ -z "$saved_endpoint" ]; then
  echo "Runtime legacy detectado; se usará únicamente el contexto Docker actual (${current_context})." >&2
  legacy_frontend_port="$(read_runtime_value FRONTEND_HOST_PORT)"
  if env -u DOCKER_HOST -u DOCKER_CONTEXT -u BACKEND_HOST_PORT -u COMPOSE_PROJECT_NAME \
      FRONTEND_HOST_PORT="${legacy_frontend_port:-0}" \
      docker --context "$current_context" compose -p "$compose_project_name" --env-file "$RUNTIME_ENV_FILE" down --remove-orphans; then
    rm -f "$RUNTIME_ENV_FILE"
  else
    echo "No se pudo detener el runtime legacy; se conserva ${RUNTIME_ENV_FILE} para reintentar." >&2
    exit 1
  fi
  exit 0
fi

if [ "$saved_context" != "$current_context" ] || [ "$saved_endpoint" != "$current_endpoint" ]; then
  echo "El contexto Docker actual no coincide con el contexto que creó el entorno." >&2
  echo "Contexto guardado: ${saved_context}; contexto actual: ${current_context}." >&2
  exit 1
fi

if env -u DOCKER_HOST -u DOCKER_CONTEXT -u BACKEND_HOST_PORT -u FRONTEND_HOST_PORT -u COMPOSE_PROJECT_NAME \
    docker --context "$saved_context" compose -p "$compose_project_name" --env-file "$RUNTIME_ENV_FILE" down --remove-orphans; then
  rm -f "$RUNTIME_ENV_FILE"
else
  echo "No se pudo detener Compose; se conserva ${RUNTIME_ENV_FILE} para reintentar." >&2
  exit 1
fi
