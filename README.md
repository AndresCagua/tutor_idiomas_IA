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

Antes del primer arranque, configurá las variables sin subirlas al repositorio:

```bash
export TUTOR_ACCESS_TOKENS='cambia-este-token=usuario-local'
export TUTOR_GEMINI_API_KEY=''
```

`scripts/start-local.sh` requiere Bash 4, `flock`, `python3` y `curl`; selecciona un puerto publicado libre y deriva un nombre Compose distinto para cada checkout en cada arranque. No configures un puerto fijo ni compartas el nombre del proyecto Compose entre checkouts.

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

La conversación requiere `TUTOR_GEMINI_API_KEY` para usar Gemini. Docker Compose transmite esa variable al contenedor sin incorporarla a la imagen. Los endpoints de sesiones y mensajes requieren `Authorization: Bearer <token>`; el formato de desarrollo es `token=usuario` en `TUTOR_ACCESS_TOKENS`. Los tests usan un gateway falso o un transporte HTTP simulado y no consumen cuota real.

## Persistencia local

Slice 2 agrega sesiones y mensajes con SQLAlchemy 2 asíncrono y SQLite. Docker Compose ejecuta `alembic upgrade head` dentro del contenedor usando la misma `TUTOR_DATABASE_URL` que la aplicación y persiste `/app/data/tutor.db` en un volumen nombrado. Para checks locales, desde `backend`, configurar `TUTOR_DATABASE_URL` si hace falta y ejecutar:

```bash
alembic upgrade head
```

La API expone `POST /api/v1/sessions`, `GET /api/v1/sessions` y `GET /api/v1/sessions/{session_id}`. Los objetivos válidos son `conversation`, `technical_interview`, `grammar` y `vocabulary`.
