#!/usr/bin/env bash
set -Eeuo pipefail

# Levanta el entorno y selecciona un puerto libre del host en cada ejecución.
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
read_runtime_value() {
  awk -F= -v key="$1" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$RUNTIME_ENV_FILE"
}

if [ -f "$RUNTIME_ENV_FILE" ]; then
  existing_project="$(read_runtime_value COMPOSE_PROJECT_NAME)"
  if [ -n "$existing_project" ] && [ -n "$(env -u BACKEND_HOST_PORT docker compose -p "$existing_project" --env-file "$RUNTIME_ENV_FILE" ps --status running -q backend 2>/dev/null || true)" ]; then
    echo "Ya existe un backend activo para el proyecto Compose ${existing_project}. Ejecutá stop-local.sh antes de iniciar otro." >&2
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

BACKEND_HOST_PORT="$(find_free_port "${BACKEND_PORT_START:-18000}")"
COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-tutor_idiomas_ia}"
printf 'BACKEND_HOST_PORT=%s\nCOMPOSE_PROJECT_NAME=%s\n' "$BACKEND_HOST_PORT" "$COMPOSE_PROJECT_NAME" > "$RUNTIME_ENV_FILE"

compose() {
  env -u BACKEND_HOST_PORT env -u COMPOSE_PROJECT_NAME docker compose -p "$COMPOSE_PROJECT_NAME" --env-file "$RUNTIME_ENV_FILE" "$@"
}

cleanup_after_failure() {
  if compose down; then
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
if [ "$published_mapping" != "127.0.0.1:${BACKEND_HOST_PORT}" ]; then
  echo "La publicación real (${published_mapping:-sin publicación}) no coincide con el puerto esperado." >&2
  cleanup_after_failure
  exit 1
fi

health_url="http://127.0.0.1:${BACKEND_HOST_PORT}/health"
for attempt in {1..30}; do
  if curl --connect-timeout 1 --max-time 2 --fail --silent "$health_url" >/dev/null; then
    echo "Backend: http://127.0.0.1:${BACKEND_HOST_PORT}"
    echo "Health:  ${health_url}"
    echo "Docs:    http://127.0.0.1:${BACKEND_HOST_PORT}/docs"
    exit 0
  fi
  sleep 1
done

echo "El backend no respondió en ${health_url} después de esperar 30 segundos." >&2
cleanup_after_failure
exit 1
