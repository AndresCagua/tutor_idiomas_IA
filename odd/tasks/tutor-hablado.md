# Feature: Tutor hablado para práctica de speaking

Especificación de trabajo: corrección de alcance solicitada por el usuario después del merge de la PR #8.
Rama: `fix/diagnostica-gemini-local`.
Entrega: commits locales únicamente; no crear PR ni hacer push hasta autorización explícita.

## Specs

- **S1:** "el mayor trabajo de tutor es para mejorar el speakin"
- **S2:** "el tutor me debe de oir hablar y me debe de corregir mi speakeing"
- **S3:** "debes de trabajar con el microfono y los parlantes"
- **S4:** La primera versión usará interacción push-to-talk.
- **S5:** El backend procesará el audio mediante proveedores; el cliente capturará micrófono y reproducirá la respuesta por parlantes.
- **S6:** La primera evaluación corregirá la transcripción y dará feedback de fluidez; no prometerá evaluación fonética detallada.
- **S7:** Se conservarán transcript y feedback, pero no audio crudo.
- **S8:** Se mantendrá el flujo de conversación escrita como fallback.

## Tasks

- **T1 — S1-S8 — route: specification — commit: pending** — Actualizar `spec.md`, el documento ODD canónico y documentar límites, privacidad y decisiones de voz.
- **T2 — S2,S5-S7 — route: contract — commit: pending** — Diseñar el contrato de turno hablado, límites de duración/tamaño, errores, STT/TTS y configuración por entorno.
- **T3 — S2,S5-S8 — route: backend — commit: pending** — Implementar el flujo de audio en FastAPI con puertos aislados, transcript, feedback y respuesta hablada.
- **T4 — S2,S3,S8 — route: web — commit: pending** — Capturar audio con permisos del navegador, enviarlo, mostrar transcript/feedback y reproducir audio.
- **T5 — S2,S3,S8 — route: mobile — commit: pending** — Capturar audio con permisos nativos, enviarlo, mostrar feedback y reproducir audio por parlantes.
- **T6 — S1-S8 — route: verification — commit: pending** — Ejecutar tests sin cuota real, checks de web/mobile/backend y prueba local con proveedor configurado.

## Contrato de audio

- El cliente enviará `multipart/form-data` a `POST /api/v1/sessions/{session_id}/voice-turns` con un campo `audio` y un `language` opcional, autenticado con el bearer existente.
- El límite inicial será 60 segundos y 10 MiB por turno; se aceptarán formatos grabables por navegador y Flutter (`audio/webm`, `audio/ogg`, `audio/wav`, `audio/m4a`), rechazando tipos desconocidos.
- La respuesta JSON incluirá `transcript`, `fluency_feedback`, `tutor_text` y un `audio` opcional codificado como base64 junto con su `content_type`; el fallback textual seguirá siendo válido si TTS no está disponible.
- El backend mediará dos puertos: `SpeechAnalysisGateway` para transcript/fluidez y `SpeechSynthesisGateway` para audio de respuesta. Ningún cliente recibirá la clave del proveedor.
- La implementación inicial usará un análisis multimodal de Gemini para transcript y feedback; la síntesis se configurará mediante un adaptador separado y será sustituible sin tocar dominio/aplicación.
- Se persistirán transcript, feedback y mensajes de texto en la sesión; el audio crudo y el audio sintetizado no se persistirán.
- Los tests usarán gateways falsos y verificarán límites, autenticación, aislamiento, errores de proveedor, no persistencia de bytes y fallback textual.

## Log

- **L1:** "si es verda ya esta contestando, ahora se viene un \"mayor fix\" que a la final no captaste desde el inicio de la aplicación, el mayor trabajo de tutor es para mejorar el speakin, asi que el tutor me debe de oir hablar y me debe de corregir mi speakeing, debes de trabajar con el microfono y los parlantes"
- **L2:** El usuario eligió push-to-talk, procesamiento en backend con proveedores, corrección de transcripción + fluidez y conservar solo transcript y feedback; no crear PR hasta autorización explícita.
- **L3:** La investigación del repositorio confirmó que la especificación anterior excluía audio, no existen dependencias de grabación/reproducción y el flujo actual es texto JSON.
- **L4:** La investigación del proveedor confirmó que Gemini puede recibir audio para transcripción mediante `generateContent`, que existen modelos de audio en la documentación vigente y que el Live API es una alternativa de tiempo real, pero la primera entrega usará push-to-talk.
