# Tutor de inglés con IA — Especificación del proyecto

**Estado:** Aprobado después de revisión humana
**Fecha:** 2026-12-05
**Propósito:** construir una aplicación gratuita para practicar inglés y, al mismo tiempo, ejercitar competencias técnicas relevantes para una propuesta laboral de backend.

## 1. Contexto y objetivo

El producto será un tutor personal de inglés con una primera versión enfocada en conversación escrita, corrección, vocabulario, gramática y práctica para entrevistas técnicas. La aplicación deberá servir también como proyecto demostrable de ingeniería profesional: backend multiarchivo, pruebas automatizadas, integración con un proveedor de IA, frontend web, aplicación mobile, documentación, revisión de código y evolución por slices pequeños.

La integración gratuita con Gemini tomará como referencia una implementación previa de cliente aislado. En particular, se estudiará el patrón de configuración por variables de entorno, timeouts, reintentos limitados, traducción de errores del proveedor y pruebas del servicio sin depender de la red.

Este repositorio es público por diseño: no se incluirán nombres de empresas, rutas locales, credenciales, identificadores de entrevistas, información de empleadores, archivos `.env`, claves de API ni referencias privadas.

## 2. Requerimientos confirmados

Los requerimientos públicos del proyecto son:

- Crear un tutor de idiomas inicialmente enfocado en inglés.
- Usar FastAPI para el backend.
- Usar Astro con TypeScript para la aplicación web.
- Usar Flutter para la aplicación mobile.
- Integrar un proveedor gratuito de IA mediante un adaptador aislado.
- Dividir el trabajo en slices revisables.
- Escribir commits y comentarios del código en español.
- Usar el formato `YYYYMMDD descripción en español` para los commits.
- Abrir una PR por cada slice terminado para revisión automatizada.
- Levantar todo mediante contenedores.
- Detectar y asignar puertos publicados dinámicamente en cada arranque.

### 2.1 Decisiones de idioma y repositorio

- La conversación del producto será inicialmente en inglés.
- El código seguirá las convenciones técnicas del ecosistema usado.
- Los comentarios del código, documentación del proyecto y mensajes visibles definidos por el equipo se escribirán en español, salvo textos que deban ser ejemplos de inglés para el estudiante.
- Los commits usarán exactamente el patrón `YYYYMMDD descripción en español`, por ejemplo: `20260221 crea estructura inicial del backend`.
- Cada slice terminado deberá quedar aislado en una PR para revisión de CodeRabbit en GitHub.
- No se publicarán secretos, claves de Gemini ni archivos `.env` reales.

## 3. Alcance del MVP

### Incluido

1. Crear una sesión de práctica por objetivo: conversación, entrevista técnica, gramática o vocabulario.
2. Enviar mensajes del estudiante y recibir una respuesta de Gemini.
3. Pedir corrección del último mensaje con explicación breve y una versión mejorada.
4. Registrar sesiones y mensajes localmente para poder revisar el progreso.
5. Generar ejercicios cortos de vocabulario y gramática.
6. Mostrar métricas básicas: sesiones completadas, mensajes, errores corregidos y palabras nuevas.
7. Backend FastAPI documentado con OpenAPI, pruebas unitarias e integración.
8. Aplicación web Astro con TypeScript.
9. Aplicación mobile Flutter consumiendo el mismo backend.
10. Configuración local reproducible y documentación para ejecutar el proyecto.
11. Práctica oral push-to-talk: capturar la voz del estudiante con micrófono, transcribirla, devolver corrección de transcripción y fluidez, y reproducir la respuesta del tutor por parlantes.
12. Conservar únicamente transcript y feedback de voz; eliminar el audio crudo después de procesarlo.

### Fuera del MVP

- Conversación de voz continua con detección automática de voz e interrupciones.
- Evaluación fonética detallada de fonemas, acento o pronunciación clínica.
- Pagos, cuentas multiusuario y sincronización entre dispositivos.
- Panel administrativo.
- Entrenamiento o fine-tuning de un modelo propio.
- Dependencia obligatoria de servicios pagos.
- Traducción completa de toda la interfaz a varios idiomas.

## 4. Arquitectura propuesta

### 4.1 Forma general

Se construirá un **monolito modular** con límites claros, no microservicios. Para este proyecto personal ofrece menor costo operativo y permite demostrar separación de responsabilidades, testing y evolución sin agregar infraestructura innecesaria.

El backend usará una arquitectura inspirada en **Clean Architecture / Hexagonal Architecture**:

```text
Interfaces externas
  ├─ API HTTP FastAPI
  ├─ Persistencia SQL
  └─ Cliente Gemini
          ↓
Adaptadores
          ↓
Casos de uso de aplicación
          ↓
Dominio y puertos
```

La regla principal es que el dominio no dependa de FastAPI, SQLAlchemy, Gemini ni detalles de transporte.

### 4.2 Estructura prevista del backend

```text
backend/
├── pyproject.toml
├── alembic.ini
├── migrations/
├── src/
│   └── tutor/
│       ├── main.py                 # composición de la aplicación
│       ├── config/                 # settings y configuración
│       ├── domain/                 # entidades, value objects y reglas
│       ├── application/            # casos de uso y puertos
│       ├── infrastructure/         # DB, Gemini, logging y adaptadores
│       └── presentation/
│           └── http/               # routers, schemas y manejo de errores
└── tests/
    ├── unit/
    └── integration/
```

Reglas del backend:

- Routers delgados: validan entrada HTTP, llaman casos de uso y traducen la respuesta.
- Casos de uso explícitos, con dependencias inyectadas por constructor o funciones de composición.
- Puertos definidos en `application`; adaptadores concretos en `infrastructure`.
- Modelos de persistencia separados de entidades de dominio y schemas HTTP.
- Errores de proveedor convertidos a errores de aplicación seguros y consistentes.
- Configuración mediante `pydantic-settings` y variables de entorno.
- SQLAlchemy 2 async + Alembic, con SQLite local para comenzar y PostgreSQL como destino compatible.
- `httpx` para Gemini, con timeout, reintentos acotados y control de respuestas vacías o inválidas.
- `pytest`, `pytest-asyncio`, `httpx` y cobertura enfocada en contratos públicos.
- Logging estructurado sin prompts completos ni secretos.
- Health check separado de la disponibilidad de Gemini.

### 4.3 Cliente gratuito de Gemini

El proveedor se encapsulará detrás de un puerto, por ejemplo `LanguageModelGateway`. La primera implementación será `GeminiGateway` y seguirá estos principios observados en una implementación previa:

- API key solo desde configuración del entorno.
- URL base y modelo configurables.
- Timeout de conexión y lectura.
- Reintentos solamente para errores transitorios, como `429` y respuestas `5xx`.
- No reintentar errores de validación o respuestas inválidas sin límite.
- Mensajes públicos sin detalles internos del proveedor.
- Tests con gateway falso o mock, sin consumir cuota real.
- Prompts delimitados y separados por caso de uso.
- Límite de longitud de entrada y salida para proteger la cuota gratuita.

La selección exacta del modelo y sus límites se validará durante el slice de integración, sin hardcodear una afirmación que pueda quedar obsoleta.

### 4.4 Frontend web

```text
frontend-web/
├── astro.config.*
├── src/
│   ├── pages/
│   ├── components/
│   ├── layouts/
│   ├── lib/api/                 # cliente HTTP y tipos
│   ├── features/                # conversación, ejercicios y progreso
│   └── styles/
└── tests/
```

Astro se usará como shell web y TypeScript como lenguaje principal. La lógica de comunicación con el backend quedará en módulos testeables, no dispersa en componentes.

### 4.5 Aplicación mobile

Flutter consumirá el mismo contrato HTTP y tendrá separación inicial entre:

```text
mobile/
├── lib/
│   ├── core/                    # configuración, errores y HTTP
│   ├── features/                # conversación, ejercicios y progreso
│   └── shared/                  # widgets y modelos comunes
└── test/
```

No se duplicará lógica de negocio del backend en Flutter; el cliente se ocupará de presentación, estado local y consumo del contrato.

### 4.6 Contenedores y puertos dinámicos

Todo el entorno local deberá levantarse mediante contenedores. La solución deberá incluir Dockerfiles, un archivo de Compose y scripts de arranque/parada documentados.

Los puertos publicados en la PC no podrán estar fijados de forma permanente. En cada ejecución de arranque, un script deberá:

1. Detectar puertos disponibles en la interfaz local.
2. Seleccionar puertos libres para los servicios que necesiten exposición al host.
3. Generar o exportar la configuración temporal de esa ejecución.
4. Levantar los contenedores usando esos puertos.
5. Mostrar al usuario las URLs finales de backend, web, documentación y cualquier servicio auxiliar.
6. Liberar o limpiar la configuración generada al detener el entorno.

Los puertos internos de comunicación entre contenedores podrán ser estables porque pertenecen a la red privada de Compose; la restricción de dinamismo aplica a los puertos publicados en la PC. El mecanismo debe evitar carreras básicas entre la comprobación y el bind, y debe fallar con un mensaje claro si un puerto deja de estar disponible al arrancar.

La aplicación web y Flutter deberán recibir la URL del backend mediante configuración de entorno o configuración de desarrollo generada, nunca mediante un puerto hardcodeado en el código fuente.

## 5. Contrato funcional inicial

Los nombres y payloads definitivos se fijarán en el slice correspondiente y deberán quedar documentados en OpenAPI.

### Sesiones

- `POST /api/v1/sessions`: crea una sesión con objetivo y nivel.
- `GET /api/v1/sessions`: lista sesiones recientes.
- `GET /api/v1/sessions/{session_id}`: obtiene una sesión con sus mensajes.
- `POST /api/v1/sessions/{session_id}/messages`: envía un mensaje y obtiene respuesta del tutor.
- `POST /api/v1/sessions/{session_id}/corrections`: solicita corrección del mensaje indicado.

### Práctica

- `POST /api/v1/exercises`: genera un ejercicio según tipo y nivel.
- `POST /api/v1/exercises/{exercise_id}/answers`: evalúa una respuesta.

### Práctica oral

- `POST /api/v1/sessions/{session_id}/voice-turns`: recibe un audio push-to-talk, devuelve transcript, feedback de fluidez, respuesta textual del tutor y audio reproducible. El audio de respuesta puede ser `null` aunque la respuesta sea correcta cuando se usa el fallback textual; `tutor_text` permite continuar sin audio.
- El audio se procesa en memoria o almacenamiento temporal controlado y se elimina al finalizar; transcript y feedback se integran al historial de la sesión.
- El contrato definirá límites de duración/tamaño, formatos aceptados, errores de permisos, proveedor no disponible y fallback escrito.

### Progreso y operación

- `GET /api/v1/progress`: devuelve métricas básicas.
- `GET /health`: verifica que la aplicación está viva.
- `GET /ready`: verifica dependencias locales necesarias, sin hacer una llamada costosa a Gemini.

Todos los endpoints deberán definir respuestas de error consistentes, validación de entrada y ejemplos útiles en OpenAPI.

## 6. Slices de implementación

Cada slice debe ser pequeño, demostrable y revisable por separado. Al terminar un slice se ejecutan sus checks, se crea un commit con el formato acordado y se prepara una PR independiente para CodeRabbit. No se abre la PR si las pruebas o la documentación del slice están incompletas.

### Slice 0 — Decisiones, repositorio y contrato de trabajo

**Objetivo:** dejar aprobada esta especificación y preparar el proyecto para trabajo incremental.

**Entregables:**

- `spec.md` revisado y aprobado.
- Estructura inicial de documentación.
- Reglas de idioma, commits, PRs y revisión.
- Decisión documentada de monolito modular + Clean/Hexagonal Architecture.
- Decisión documentada de Gemini detrás de un puerto.
- Confirmación de si se usará un monorepo para backend, web y mobile.
- Decisión documentada de ejecución completa mediante contenedores.
- Contrato del mecanismo de selección de puertos dinámicos en cada arranque.

**Checks:** revisión humana del documento, coherencia de alcance y prueba de que el diseño no fija puertos del host.

### Slice 1 — Bootstrap del backend profesional

**Objetivo:** crear FastAPI ejecutable con configuración, composición, health checks, linting, typing y testing.

**Entregables:**

- `pyproject.toml` y dependencias mínimas.
- Paquete `src/tutor` con límites iniciales.
- Configuración por entorno.
- `GET /health` y `GET /ready`.
- Manejo global de errores.
- Tests unitarios y de API.
- Dockerfile reproducible del backend.
- Compose y script de arranque con puertos del host seleccionados dinámicamente.
- README de ejecución local con URLs impresas por cada arranque.

**Checks:** `pytest`, lint, type check, build de imagen, arranque desde cero y verificación de que dos arranques pueden elegir puertos distintos disponibles.

### Slice 2 — Dominio y persistencia de sesiones

**Objetivo:** modelar sesiones, mensajes y objetivos sin acoplar el dominio al ORM.

**Entregables:**

- Entidades y reglas de dominio.
- Puertos de repositorio.
- Modelos SQLAlchemy y mappers.
- Alembic.
- SQLite local.
- Casos de uso de crear, listar y consultar sesiones.
- Tests de dominio, aplicación e integración de persistencia.

**Checks:** migración desde base vacía, consultas y comportamiento ante entrada inválida.

### Slice 3 — Gateway de Gemini y conversación

**Objetivo:** integrar el proveedor gratuito sin contaminar el dominio ni los casos de uso con detalles HTTP.

**Entregables:**

- Puerto `LanguageModelGateway`.
- Adaptador Gemini configurable.
- Timeouts y reintentos acotados.
- Prompts para conversación y corrección.
- Caso de uso de enviar mensaje.
- Persistencia de mensajes solo después de validaciones necesarias.
- Tests con gateway falso y respuestas de error simuladas.

**Checks:** no se usa red en tests; se cubren éxito, `429`, `5xx`, timeout, respuesta vacía y cuota/configuración ausente.

### Slice 4 — Corrección y ejercicios

**Objetivo:** agregar práctica guiada más allá del chat libre.

**Entregables:**

- Corrección del último mensaje.
- Generación de ejercicios de vocabulario y gramática.
- Evaluación de respuestas.
- Schemas y errores de validación.
- Tests de casos de uso y endpoints.

**Checks:** prompts delimitados, salida inválida del modelo controlada y respuestas reproducibles mediante gateway falso.

### Slice 5 — Contrato web Astro + TypeScript

**Objetivo:** construir la primera interfaz usable para practicar desde el navegador.

**Entregables:**

- Proyecto Astro.
- Cliente HTTP tipado.
- Pantallas de inicio, sesión, conversación, corrección y progreso.
- Estados de carga, error y vacío.
- Tests de módulos críticos.
- README de desarrollo.

**Checks:** build, type check, tests y verificación manual de flujo principal.

### Slice 6 — Aplicación mobile Flutter

**Objetivo:** consumir el mismo backend desde una aplicación mobile mínima.

**Entregables:**

- Proyecto Flutter.
- Cliente HTTP y modelos.
- Pantallas de sesión y conversación.
- Manejo de estados y errores.
- Tests unitarios y de widgets del flujo principal.

**Checks:** `flutter test`, análisis estático y ejecución en dispositivo/emulador disponible.

### Slice 7 — Progreso, calidad y observabilidad

**Objetivo:** entregar métricas útiles y demostrar prácticas de producción.

**Entregables:**

- Métricas básicas de práctica.
- Logging estructurado y correlation/request id.
- Límites de entrada y protección de cuota.
- Cobertura de pruebas significativa.
- Verificación de contratos OpenAPI.
- Documentación de troubleshooting.

**Checks:** pruebas de límites, errores sin filtración de secretos y revisión de logs.

### Slice 8 — Simulación de entrevista técnica y hardening

**Objetivo:** convertir el proyecto en una evidencia directa de las competencias de la vacante.

**Entregables:**

- Modo de práctica de entrevista técnica en inglés.
- Dataset o fixtures de escenarios realistas.
- Tareas de bug fixing, feature, refactor y test generation documentadas.
- Guía de decisiones técnicas y trade-offs.
- Checklist de code review.
- Simulación de revisión de PR con CodeRabbit.
- Revisión final de arquitectura, tests y documentación.

**Checks:** ejecución completa del flujo, suite completa y revisión manual de escenarios.

## 7. Criterios de calidad por slice

Cada slice deberá cumplir, antes de considerarse terminado:

1. Tener una especificación verificable y un alcance acotado.
2. Incluir tests para cada regla observable introducida o modificada.
3. Mantener los tests deterministas y sin depender de Gemini real.
4. Mantener documentación y ayuda actualizadas cuando cambie un contrato.
5. Mostrar errores seguros, claros y accionables.
6. Evitar secretos en código, fixtures, logs y commits.
7. Mantener separación entre dominio, aplicación, infraestructura y presentación.
8. Tener un commit descriptivo en español con formato `YYYYMMDD descripción`.
9. Tener una PR independiente para revisión de CodeRabbit.
10. Registrar en la PR qué se cambió, cómo se verificó y qué queda fuera.
11. No fijar puertos del host en código, Compose ni documentación; las URLs deben reflejar la asignación de cada arranque.

## 8. Riesgos y decisiones pendientes para revisar

- **Cuota gratuita de Gemini:** los límites pueden cambiar; se mitigará con configuración, límites de entrada, mocks y mensajes de disponibilidad.
- **Persistencia:** comenzar con SQLite reduce fricción; PostgreSQL será el destino compatible para demostrar una migración profesional.
- **Autenticación:** se excluye del MVP para priorizar la entrevista y el flujo individual. Si se requiere sincronización multiusuario, se abrirá un slice separado.
- **Audio:** ahora forma parte del MVP como práctica oral push-to-talk. El backend mediará los proveedores, se impondrán límites de duración y tamaño, y no se conservará el audio crudo.
- **Voz continua:** queda fuera de esta primera entrega para evitar introducir streaming bidireccional, detección de voz e interrupciones antes de validar el flujo push-to-talk.
- **Evaluación oral:** la primera versión corregirá transcript y fluidez; no afirmará medir fonemas o pronunciación detallada sin un proveedor especializado y pruebas suficientes.
- **Tiempo de entrevista:** la prioridad inmediata es que Slice 0, Slice 1 y una versión vertical de Slice 3 sean suficientemente sólidos para mostrar criterio técnico.
- **Repositorio Git:** el proyecto actual todavía requiere confirmar o inicializar su repositorio antes de crear commits y PRs.
- **Asignación dinámica de puertos:** reservar un puerto después de comprobarlo puede tener una carrera; el arranque debe delegar la reserva final al bind de Docker y reportar cualquier conflicto sin dejar un entorno parcialmente levantado.
- **URLs generadas:** web, Flutter y documentación necesitan una fuente de configuración por ejecución; no se deben ocultar puertos dinámicos en constantes del frontend.

## 9. Orden recomendado para los próximos dos días

1. Revisar y aprobar este `spec.md`.
2. Ejecutar Slice 0 y dejar el repositorio listo.
3. Implementar Slice 1 con tests y documentación.
4. Implementar una versión vertical de Slice 2 + Slice 3: crear sesión, enviar mensaje y responder con Gemini mockeado.
5. Preparar una demo web mínima o un cliente HTTP reproducible.
6. Practicar en inglés cómo explicar arquitectura, testing, errores, reintentos, trade-offs y debugging.
7. Dejar los slices posteriores documentados como roadmap, sin sacrificar calidad por cantidad.

## 10. Registro de cambios de la especificación

- **L1 — Solicitud pública:** crear un tutor de idiomas en inglés como preparación para una propuesta laboral de backend; usar FastAPI, Astro con TypeScript, Flutter, un proveedor gratuito de IA, slices revisables, commits y comentarios en español, y una arquitectura profesional para FastAPI.
- **L2 — 2026-02-21:** se propuso un monolito modular con Clean/Hexagonal Architecture, persistencia SQL desacoplada, gateway de Gemini y un MVP priorizado.
- **L3 — 2026-02-21:** se agregó el requisito de ejecutar todo mediante contenedores y seleccionar puertos publicados dinámicamente en cada arranque.
- **L4 — 2026-02-21:** después de la revisión humana se aprobó el spec y se eliminaron nombres de compañías, rutas locales y demás información sensible para mantener el repositorio apto para publicación.
- **L5 — 2026-12-06:** el usuario redefinió el objetivo principal: "el mayor trabajo de tutor es para mejorar el speakin, asi que el tutor me debe de oir hablar y me debe de corregir mi speakeing, debes de trabajar con el microfono y los parlantes". Se incorpora práctica oral push-to-talk con procesamiento backend, corrección de transcript y fluidez, conservación de transcript/feedback y eliminación del audio crudo.
