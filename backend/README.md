# Backend del tutor de inglés

## Contrato HTTP

La API FastAPI expone documentación OpenAPI en `/docs` y `/openapi.json`. Los endpoints protegidos usan `Authorization: Bearer <token>` y mantienen el aislamiento por usuario.

`GET /api/v1/progress` devuelve métricas derivadas de las sesiones y mensajes persistidos del usuario autenticado, además de los ejercicios evaluados que aún conserva el almacén temporal:

```json
{
  "sessions_completed": 1,
  "messages": 4,
  "corrected_errors": 0,
  "new_words": 0,
  "exercises_attempted": 2,
  "exercises_correct": 1
}
```

En este MVP no se persisten cierres explícitos de sesión, correcciones de mensajes ni vocabulario nuevo; por eso esas métricas se expresan conservadoramente como `0`. Una sesión con al menos un mensaje del estudiante cuenta como completada.

## Turnos hablados push-to-talk

`POST /api/v1/sessions/{session_id}/voice-turns?language=en` recibe `multipart/form-data` con el campo `audio`; `language` es un parámetro de consulta opcional, no un campo multipart. Acepta `audio/webm`, `audio/ogg`, `audio/wav` y `audio/m4a`, con un máximo de 10 MiB; el cliente debe limitar la grabación a 60 segundos. Gemini analiza transcripción y fluidez mediante un gateway, sin evaluación fonética detallada. En el primer turno se guarda el párrafo generado y el siguiente paso como mensaje del tutor, junto con el estado del ejercicio; el feedback inicial no se persiste. En los turnos siguientes se conservan los intentos textuales del ejercicio. Nunca se persisten bytes de audio.

La síntesis usa un puerto separado. El proveedor local recomendado es Kokoro: `TUTOR_TTS_PROVIDER=kokoro`, `TUTOR_KOKORO_LANGUAGE=a` y `TUTOR_KOKORO_VOICE=af_heart`. El backend genera un WAV PCM de 24 kHz en memoria, no lo persiste y conserva el modelo cargado mientras vive el proceso. La imagen instala `espeak-ng` y PyTorch 2.6 CPU, requisito de la versión actual de Kokoro; la primera síntesis puede tardar mientras se descarga el modelo desde Hugging Face. Esta alternativa no requiere cuenta, tarjeta, API key ni cuota externa.

Gemini TTS se conserva como proveedor alternativo: configure `TUTOR_TTS_PROVIDER=gemini`, `TUTOR_GEMINI_TTS_MODEL=gemini-3.8-flash-tts` y, opcionalmente, `TUTOR_GEMINI_TTS_VOICE=Kore`. El backend llama a `POST /v1beta/interactions` con `response_format=audio`, convierte el audio completado (normalmente WAV) a base64 y nunca lo persiste. Si el modelo no está configurado o el proveedor falla, la respuesta devuelve `audio: null` y `tutor_text` sigue siendo el fallback seguro.

## Práctica de entrevistas técnicas

`POST /api/v1/interviews/scenarios` genera un escenario autenticado con `role` y `level`. La respuesta contiene una consigna explícita y un `checklist` acotado (hasta 8 criterios). `POST /api/v1/interviews/scenarios/{id}/answers` evalúa una respuesta de hasta 4.000 caracteres y devuelve un puntaje de 0 a 100, feedback y un resultado booleano por criterio. Los escenarios y evaluaciones quedan aislados por usuario; una evaluación repetida devuelve el resultado guardado y no vuelve a consumir Gemini.

Las entradas y salidas del modelo se validan estrictamente como JSON, se limitan en tamaño y nunca se interpretan como instrucciones. Las respuestas malformadas del proveedor producen `502`; los escenarios pendientes se limitan a 20 por usuario para evitar acumulación abusiva. No se envían prompts ni respuestas del estudiante a los logs.

## Observabilidad

Cada respuesta incluye `X-Request-ID` (se acepta un UUID entrante o se genera uno nuevo). El logger `tutor.http` emite una línea JSON con evento, ruta, método, estado, duración y correlation id. No registra tokens, contenido de mensajes, prompts ni respuestas del modelo.

## Checks

```bash
pytest
```
