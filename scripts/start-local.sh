#!/usr/bin/env bash
set -Eeuo pipefail

# Levanta el entorno y selecciona un puerto libre del host en cada ejecución.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

LIFECYCLE_LOCK=".runtime.lock"
if ! mkdir "$LIFECYCLE_LOCK" 2>/dev/null; then
  echo "Ya hay otra operación de inicio o detención en ejecución." >&2
  exit 1
fi
trap 'rmdir "$LIFECYCLE_LOCK" 2>/dev/null || true' EXIT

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
RUNTIME_ENV_FILE=".runtime.env"
printf 'BACKEND_HOST_PORT=%s\n' "$BACKEND_HOST_PORT" > "$RUNTIME_ENV_FILE"

compose() {
  env -u BACKEND_HOST_PORT docker compose --env-file "$RUNTIME_ENV_FILE" "$@"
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
