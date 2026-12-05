# Tutor de inglés con IA

Aplicación gratuita para practicar inglés mediante una API FastAPI, una aplicación web Astro y una aplicación mobile Flutter.

## Estado

El Slice 1 implementa el bootstrap del backend y su ejecución local contenerizada.

## Requisitos

- Docker y Docker Compose.
- Bash 4 o superior y `flock` para coordinar el ciclo de vida local.
- `python3` para ejecutar `scripts/start-local.sh`.
- `curl` para que el script pueda comprobar el health check.
- Python 3.11 o superior para ejecutar checks locales.
- Git.

## Ejecutar el backend

`scripts/start-local.sh` requiere Bash 4, `flock`, `python3` y `curl`; selecciona un puerto publicado libre y deriva un nombre Compose distinto para cada checkout en cada arranque. No configures un puerto fijo en el código ni en Compose. Podés sobrescribir `COMPOSE_PROJECT_NAME` explícitamente cuando necesites compartir un proyecto.

```bash
./scripts/start-local.sh
```

El script imprime las URLs generadas para la API, health check y documentación OpenAPI. Para detener el entorno:

```bash
./scripts/stop-local.sh
```

Los puertos internos de Compose permanecen en `8000`; solo el puerto publicado en la PC es dinámico.

## Checks del backend

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -e '.[test,dev]'
pytest
ruff check .
mypy src
```

No se requiere una clave de IA para este slice. Las integraciones externas se agregarán detrás de puertos en slices posteriores.
