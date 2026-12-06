# Feature: Tutor de inglés con IA

Especificación canónica: [`../../spec.md`](../../spec.md).
Este documento organiza la ejecución ODD y conserva la trazabilidad de tareas, specs y commits.

## Specs

- **S1:** El producto será un tutor personal de inglés con conversación escrita, corrección, vocabulario, gramática y práctica para entrevistas técnicas.
- **S2:** El backend será FastAPI y seguirá un monolito modular con Clean/Hexagonal Architecture; dominio y aplicación no dependerán de FastAPI, SQLAlchemy ni Gemini.
- **S3:** La IA gratuita será Gemini, encapsulada detrás de un puerto y con configuración por entorno, timeout, reintentos acotados y tests sin red.
- **S4:** La aplicación web será Astro con TypeScript y la mobile será Flutter; ambas consumirán el mismo contrato HTTP.
- **S5:** El trabajo se dividirá en slices; cada slice terminado tendrá checks, commit `YYYYMMDD descripción en español` y PR independiente para CodeRabbit.
- **S6:** Los commits, comentarios del código y documentación del proyecto serán en español, exceptuando el contenido didáctico en inglés.
- **S7:** El MVP priorizará sesiones, mensajes, correcciones, ejercicios, progreso, health checks, documentación y pruebas.
- **S8:** Todo el entorno se levantará con contenedores; los puertos publicados en la PC se detectarán y asignarán dinámicamente en cada arranque, y se mostrarán las URLs resultantes.

## Tasks

- **T0 — S1-S8 — route: decisión y especificación — commit: aprobado en documentación** — Revisar y aprobar `spec.md`, estructura del repositorio, alcance del MVP, arquitectura, contenedores y estrategia de puertos dinámicos.
- **T1 — S2,S5-S8 — route: backend bootstrap — commit: pendiente** — Crear FastAPI, configuración, health checks, errores, testing, Dockerfile, Compose y arranque con puertos publicados dinámicos.
- **T2 — S2,S7 — route: dominio y persistencia — commit: pendiente** — Crear sesiones/mensajes, puertos, SQLAlchemy, Alembic, SQLite y casos de uso.
- **T3 — S2,S3,S7 — route: Gemini y conversación — commit: pendiente** — Integrar gateway Gemini, prompts, reintentos y endpoint de mensajes con tests aislados.
- **T4 — S1,S7 — route: práctica — commit: pendiente** — Implementar correcciones, ejercicios y evaluación.
- **T5 — S4,S5,S7 — route: web — commit: pendiente** — Construir cliente Astro/TypeScript y flujo principal.
- **T6 — S4,S5,S7 — route: mobile — commit: pendiente** — Construir cliente Flutter y flujo principal; entregar junto con T7 y T8 en una única PR solicitada por el usuario.
- **T7 — S1,S3,S7 — route: calidad — commit: pendiente** — Agregar progreso, observabilidad, límites y verificación de contratos; entregar junto con T6 y T8 en una única PR solicitada por el usuario.
- **T8 — S1,S5,S7 — route: entrevista — commit: pendiente** — Agregar escenarios de práctica técnica, checklist de revisión y hardening final; entregar junto con T6 y T7 en una única PR solicitada por el usuario.

## Log

- **L1:** Solicitud pública: crear un tutor de idiomas en inglés como preparación para una propuesta laboral de backend; usar FastAPI, Astro con TypeScript, Flutter, un proveedor gratuito de IA, slices revisables, commits y comentarios en español y arquitectura profesional.
- **L2 — 2026-02-21:** Se creó `spec.md` con alcance, arquitectura, contrato inicial, slices 0–8, criterios de calidad y riesgos. Se propuso monolito modular con Clean/Hexagonal Architecture.
- **L3 — 2026-02-21:** Se agregó el requisito de ejecutar todo mediante contenedores y elegir puertos publicados dinámicamente en cada arranque, incluyendo la actualización de T0 y T1.
- **L4 — 2026-02-21:** Después de la revisión humana se aprobó el spec y se eliminaron nombres de compañías, rutas locales y demás información sensible.
- **L5 — 2026-12-06:** El usuario indicó: "ya listo ya hice merge de la PR. ahora vamos con dos cosas primero cierra la issue del slice 0 que ya se lo hizo y segundo realiza los tres ultimos slices y creas una nueva PR, ya sabes estamos un nuevo día, usa todo la fecha de hoy 06 de diciembre". Se cerró la issue #1 y se preparó una rama desde `main` para implementar T6, T7 y T8 conjuntamente; la entrega se hará en una única PR, usando `20261206` en los commits.
