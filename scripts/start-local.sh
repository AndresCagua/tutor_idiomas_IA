#!/usr/bin/env bash
set -Eeuo pipefail

# Levanta el entorno y selecciona un puerto libre del host en cada ejecución.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

find_free_port() {
  python3 - "$1" <<'PY'
import socket
import sys

first_port = int(sys.argv[1])
for port in range(first_port, first_port + 200):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
        candidate.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            candidate.bind(("127.0.0.1", port))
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

echo "Construyendo y levantando el backend en el puerto dinámico ${BACKEND_HOST_PORT}..."
if ! docker compose --env-file "$RUNTIME_ENV_FILE" up -d --build; then
  echo "No se pudo levantar el backend en el puerto ${BACKEND_HOST_PORT}." >&2
  echo "Verificá Docker y ejecutá nuevamente el script para seleccionar otro puerto." >&2
  docker compose --env-file "$RUNTIME_ENV_FILE" down || true
  rm -f "$RUNTIME_ENV_FILE"
  exit 1
fi

health_url="http://127.0.0.1:${BACKEND_HOST_PORT}/health"
for attempt in {1..30}; do
  if curl --fail --silent "$health_url" >/dev/null; then
    echo "Backend: http://127.0.0.1:${BACKEND_HOST_PORT}"
    echo "Health:  ${health_url}"
    echo "Docs:    http://127.0.0.1:${BACKEND_HOST_PORT}/docs"
    exit 0
  fi
  sleep 1
done

echo "El backend no respondió en ${health_url} después de esperar 30 segundos." >&2
docker compose --env-file "$RUNTIME_ENV_FILE" down
rm -f "$RUNTIME_ENV_FILE"
exit 1
