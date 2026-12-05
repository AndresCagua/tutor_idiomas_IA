#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

RUNTIME_ENV_FILE=".runtime.env"
if [ ! -f "$RUNTIME_ENV_FILE" ]; then
  echo "No se encontró la configuración de ejecución; el entorno ya puede estar detenido." >&2
  exit 0
fi

docker compose --env-file "$RUNTIME_ENV_FILE" down
rm -f "$RUNTIME_ENV_FILE"
