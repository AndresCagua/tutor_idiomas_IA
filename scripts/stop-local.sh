#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

LIFECYCLE_LOCK=".runtime.lock"
if ! mkdir "$LIFECYCLE_LOCK" 2>/dev/null; then
  echo "Ya hay otra operación de inicio o detención en ejecución." >&2
  exit 1
fi
trap 'rmdir "$LIFECYCLE_LOCK" 2>/dev/null || true' EXIT

RUNTIME_ENV_FILE=".runtime.env"
if [ ! -f "$RUNTIME_ENV_FILE" ]; then
  echo "No se encontró ${RUNTIME_ENV_FILE}; no se puede verificar ni detener el entorno de forma segura." >&2
  exit 1
fi

if env -u BACKEND_HOST_PORT docker compose --env-file "$RUNTIME_ENV_FILE" down; then
  rm -f "$RUNTIME_ENV_FILE"
else
  echo "No se pudo detener Compose; se conserva ${RUNTIME_ENV_FILE} para reintentar." >&2
  exit 1
fi
