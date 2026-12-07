#!/usr/bin/env bash
set -Eeuo pipefail

# Levanta el entorno y selecciona un puerto libre del host en cada ejecución.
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
read_local_env_value() {
  if [ -f ".env" ]; then
    awk -F= -v key="$1" '$1 == key { print substr($0, index($0, "=") + 1); exit }' .env
  fi
}
read_runtime_value() {
  awk -F= -v key="$1" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$RUNTIME_ENV_FILE"
}

if [ -z "${TUTOR_ACCESS_TOKENS:-}" ]; then
  echo "TUTOR_ACCESS_TOKENS debe definir al menos un token antes de iniciar." >&2
  exit 1
fi

has_valid_access_token=false
IFS=',' read -r -a configured_tokens <<< "$TUTOR_ACCESS_TOKENS"
for configured_token in "${configured_tokens[@]}"; do
  token_value="${configured_token%%=*}"
  user_value="${configured_token#*=}"
  token_value="${token_value#"${token_value%%[![:space:]]*}"}"
  token_value="${token_value%"${token_value##*[![:space:]]}"}"
  user_value="${user_value#"${user_value%%[![:space:]]*}"}"
  user_value="${user_value%"${user_value##*[![:space:]]}"}"
  if [ "$configured_token" != "$token_value" ] && [ -n "$token_value" ] && [ -n "$user_value" ]; then
    has_valid_access_token=true
    break
  fi
done
if [ "$has_valid_access_token" != true ]; then
  echo "TUTOR_ACCESS_TOKENS debe incluir al menos un mapping token=usuario válido." >&2
  exit 1
fi

current_docker_context="$(docker context show)"
current_docker_endpoint="$(docker context inspect --format '{{.Endpoints.docker.Host}}' "$current_docker_context")"
docker_compose() {
  if [ -n "${FRONTEND_HOST_PORT:-}" ]; then
    env -u DOCKER_HOST -u DOCKER_CONTEXT -u BACKEND_HOST_PORT -u COMPOSE_PROJECT_NAME \
      FRONTEND_HOST_PORT="$FRONTEND_HOST_PORT" \
      docker --context "$current_docker_context" compose "$@"
  else
    env -u DOCKER_HOST -u DOCKER_CONTEXT -u BACKEND_HOST_PORT -u FRONTEND_HOST_PORT -u COMPOSE_PROJECT_NAME \
      docker --context "$current_docker_context" compose "$@"
  fi
}
if [ -f "$RUNTIME_ENV_FILE" ]; then
  existing_project="$(read_runtime_value COMPOSE_PROJECT_NAME)"
  existing_context="$(read_runtime_value DOCKER_CONTEXT_NAME)"
  existing_endpoint="$(read_runtime_value DOCKER_ENDPOINT)"
  if [ -z "$existing_project" ] || [ -z "$existing_context" ] || [ -z "$existing_endpoint" ]; then
    echo "${RUNTIME_ENV_FILE} está incompleto; se conserva para recuperación manual." >&2
    exit 1
  fi
  if [ "$existing_context" != "$current_docker_context" ] || [ "$existing_endpoint" != "$current_docker_endpoint" ]; then
    echo "El contexto Docker actual no coincide con el contexto que creó el entorno." >&2
    echo "Contexto guardado: ${existing_context}; contexto actual: ${current_docker_context}." >&2
    exit 1
  fi
  existing_frontend_port="$(read_runtime_value FRONTEND_HOST_PORT)"
  if ! FRONTEND_HOST_PORT="${existing_frontend_port:-0}" docker_compose -p "$existing_project" --env-file "$RUNTIME_ENV_FILE" down --remove-orphans; then
    echo "No se pudo detener el proyecto anterior; se conserva ${RUNTIME_ENV_FILE} para reintentar." >&2
    exit 1
  fi
  rm -f "$RUNTIME_ENV_FILE"
fi

find_free_port() {
  python3 - "$1" <<'PY'
import socket
import sys

first_port = int(sys.argv[1])
for port in range(first_port, first_port + 200):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
        candidate.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            candidate.bind(("0.0.0.0", port))
        except OSError:
            continue
        print(port)
        break
else:
    raise SystemExit("No se encontró un puerto local disponible.")
PY
}

default_project_name="$(python3 - "$ROOT_DIR" <<'PY'
import hashlib
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1]).resolve()
slug = re.sub(r"[^a-z0-9]+", "_", root.name.lower()).strip("_") or "tutor"
suffix = hashlib.sha256(str(root).encode()).hexdigest()[:8]
print(f"{slug}_{suffix}")
PY
)"
BACKEND_HOST_PORT="$(find_free_port "${BACKEND_PORT_START:-18000}")"
FRONTEND_HOST_PORT="$(find_free_port "$((BACKEND_HOST_PORT + 1))")"
COMPOSE_PROJECT_NAME="$default_project_name"
GEMINI_API_KEY_VALUE="${TUTOR_GEMINI_API_KEY:-}"
if [ -z "$GEMINI_API_KEY_VALUE" ]; then
  GEMINI_API_KEY_VALUE="$(read_local_env_value TUTOR_GEMINI_API_KEY)"
fi
GEMINI_TTS_MODEL_VALUE="${TUTOR_GEMINI_TTS_MODEL:-}"
if [ -z "$GEMINI_TTS_MODEL_VALUE" ]; then
  GEMINI_TTS_MODEL_VALUE="$(read_local_env_value TUTOR_GEMINI_TTS_MODEL)"
fi
if [ -z "$GEMINI_TTS_MODEL_VALUE" ]; then
  GEMINI_TTS_MODEL_VALUE="gemini-3.8-flash-tts"
fi
GEMINI_TTS_VOICE_VALUE="${TUTOR_GEMINI_TTS_VOICE:-}"
if [ -z "$GEMINI_TTS_VOICE_VALUE" ]; then
  GEMINI_TTS_VOICE_VALUE="$(read_local_env_value TUTOR_GEMINI_TTS_VOICE)"
fi
: > "$RUNTIME_ENV_FILE"
chmod 600 "$RUNTIME_ENV_FILE"
printf 'BACKEND_HOST_PORT=%s\nFRONTEND_HOST_PORT=%s\nCOMPOSE_PROJECT_NAME=%s\nDOCKER_CONTEXT_NAME=%s\nDOCKER_ENDPOINT=%s\nTUTOR_ACCESS_TOKENS=%s\n' \
  "$BACKEND_HOST_PORT" "$FRONTEND_HOST_PORT" "$COMPOSE_PROJECT_NAME" "$current_docker_context" "$current_docker_endpoint" "$TUTOR_ACCESS_TOKENS" >> "$RUNTIME_ENV_FILE"
if [ -n "$GEMINI_API_KEY_VALUE" ]; then
  printf 'TUTOR_GEMINI_API_KEY=%s\n' "$GEMINI_API_KEY_VALUE" >> "$RUNTIME_ENV_FILE"
fi
if [ -n "$GEMINI_TTS_MODEL_VALUE" ]; then
  printf 'TUTOR_GEMINI_TTS_MODEL=%s\n' "$GEMINI_TTS_MODEL_VALUE" >> "$RUNTIME_ENV_FILE"
fi
if [ -n "$GEMINI_TTS_VOICE_VALUE" ]; then
  printf 'TUTOR_GEMINI_TTS_VOICE=%s\n' "$GEMINI_TTS_VOICE_VALUE" >> "$RUNTIME_ENV_FILE"
fi

compose() {
  docker_compose -p "$COMPOSE_PROJECT_NAME" --env-file "$RUNTIME_ENV_FILE" "$@"
}

cleanup_after_failure() {
  if compose down --remove-orphans; then
    rm -f "$RUNTIME_ENV_FILE"
  else
    echo "No se pudo limpiar Compose; se conserva ${RUNTIME_ENV_FILE} para reintentar." >&2
  fi
}

echo "Construyendo y levantando el backend en el puerto dinámico ${BACKEND_HOST_PORT}..."
if ! compose up -d --build; then
  echo "No se pudo levantar el backend en el puerto ${BACKEND_HOST_PORT}." >&2
  cleanup_after_failure
  exit 1
fi

published_mapping="$(compose port backend 8000 2>/dev/null || true)"
frontend_mapping="$(compose port frontend 80 2>/dev/null || true)"
if [ "$published_mapping" != "127.0.0.1:${BACKEND_HOST_PORT}" ] || [ "$frontend_mapping" != "127.0.0.1:${FRONTEND_HOST_PORT}" ]; then
  echo "Las publicaciones reales no coinciden con los puertos esperados." >&2
  cleanup_after_failure
  exit 1
fi

health_url="http://127.0.0.1:${BACKEND_HOST_PORT}/health"
for attempt in {1..30}; do
  if curl --connect-timeout 1 --max-time 2 --fail --silent "$health_url" >/dev/null; then
    echo "Backend:  http://127.0.0.1:${BACKEND_HOST_PORT}"
    echo "Frontend: http://127.0.0.1:${FRONTEND_HOST_PORT}"
    echo "Health:   ${health_url}"
    echo "Docs:     http://127.0.0.1:${BACKEND_HOST_PORT}/docs"
    exit 0
  fi
  sleep 1
done

echo "El backend no respondió en ${health_url} después de esperar 30 segundos." >&2
cleanup_after_failure
exit 1
