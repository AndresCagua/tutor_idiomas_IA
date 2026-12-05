#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

LIFECYCLE_LOCK=".runtime.lock"
acquire_lifecycle_lock() {
  if mkdir "$LIFECYCLE_LOCK" 2>/dev/null; then
    printf '%s\n' "$BASHPID" > "$LIFECYCLE_LOCK/pid"
    return
  fi

  owner_pid=""
  if [ -f "$LIFECYCLE_LOCK/pid" ]; then
    owner_pid="$(cat "$LIFECYCLE_LOCK/pid")"
  fi
  owner_active=false
  if [[ "$owner_pid" =~ ^[0-9]+$ ]] && kill -0 "$owner_pid" 2>/dev/null; then
    owner_command="$(ps -p "$owner_pid" -o args= 2>/dev/null || true)"
    [[ "$owner_command" == *start-local.sh* || "$owner_command" == *stop-local.sh* ]] && owner_active=true
  fi
  if [ "$owner_active" = true ]; then
    echo "Ya hay otra operación de inicio o detención en ejecución." >&2
    exit 1
  fi

  rm -rf "$LIFECYCLE_LOCK"
  mkdir "$LIFECYCLE_LOCK"
  printf '%s\n' "$BASHPID" > "$LIFECYCLE_LOCK/pid"
}
acquire_lifecycle_lock
trap 'rm -rf "$LIFECYCLE_LOCK"' EXIT

RUNTIME_ENV_FILE=".runtime.env"
if [ ! -f "$RUNTIME_ENV_FILE" ]; then
  echo "No se encontró ${RUNTIME_ENV_FILE}; no se puede verificar ni detener el entorno de forma segura." >&2
  exit 1
fi

compose_project_name="$(awk -F= '$1 == "COMPOSE_PROJECT_NAME" { print substr($0, index($0, "=") + 1); exit }' "$RUNTIME_ENV_FILE")"
if [ -z "$compose_project_name" ]; then
  echo "${RUNTIME_ENV_FILE} no contiene el proyecto Compose original." >&2
  exit 1
fi

if env -u BACKEND_HOST_PORT env -u COMPOSE_PROJECT_NAME docker compose -p "$compose_project_name" --env-file "$RUNTIME_ENV_FILE" down; then
  rm -f "$RUNTIME_ENV_FILE"
else
  echo "No se pudo detener Compose; se conserva ${RUNTIME_ENV_FILE} para reintentar." >&2
  exit 1
fi
