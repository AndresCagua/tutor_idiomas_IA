# Feature: conciencia pedagógica del tutor oral
Implementar el flujo guiado de práctica oral: entender el objetivo del alumno, generar un ejercicio en inglés, conservar el texto esperado y evaluar los intentos posteriores contra ese ejercicio.
La implementación mantiene Clean/Hexagonal, fallback escrito, privacidad sin audio persistido y commits locales sin push ni PR.

## Specs

### S1 — El tutor debe comprender el objetivo de práctica
> "Necesito practicar para una entrevista técnica que tengo de desarrollador de software back end utilizando Python Fast API."

El tutor debe interpretar la intención del alumno y responder como tutor, no limitarse a transcribir y corregir pronunciación.

### S2 — El tutor debe generar un ejercicio contextual
> "queria que el tutor me de un parrafo en ingles en base a lo que le pedí luego yo lo pronunció y alli me indique como me fue y debo mejorar."

Ante una solicitud de práctica, el tutor debe generar un párrafo en inglés relacionado con el objetivo y pedir al alumno que lo pronuncie.

### S3 — El tutor debe evaluar el intento contra el ejercicio
El siguiente turno de voz debe comparar la respuesta del alumno contra el texto esperado, informar desempeño y señalar mejoras accionables de fluidez, pausas, omisiones, adiciones y términos técnicos, sin prometer evaluación fonética detallada.

### S4 — El tutor debe continuar la práctica
Después del feedback, el tutor debe indicar un próximo paso pedagógico: repetir con foco, avanzar o responder una pregunta relacionada.

### S5 — El estado del ejercicio debe conservarse sin audio crudo
El texto del ejercicio, su estado y los intentos/feedback textuales pueden persistirse; el audio crudo y el audio sintetizado no deben persistirse.

## Tasks
- T1 [S1-S2] Diseñar contrato y estado de ejercicio oral — route: inline — commit: pendiente
- T2 [S1-S2] Implementar generación contextual del ejercicio — route: inline — commit: pendiente
- T3 [S3-S4] Implementar evaluación guiada del intento — route: inline — commit: pendiente
- T4 [S5] Persistir estado textual sin audio y adaptar API/clientes — route: inline — commit: pendiente
- T5 [S1-S5] Documentar slices y validar flujo end-to-end — route: inline — commit: 78f7940

Estado de validación: implementación completada; la prueba real del primer turno respondió HTTP 200 con ejercicio, texto esperado y siguiente paso. Una segunda prueba real en la misma sesión respondió HTTP 200 con feedback y siguiente paso. La recuperación de sesión respondió HTTP 200 con cuatro mensajes y el resumen del ejercicio. La fila persistida contiene un intento textual y no contiene campos de audio; la respuesta pública continúa exponiendo el resumen del ejercicio, no la colección completa de intentos. Hubo además 503 transitorios del proveedor Gemini durante algunas corridas consecutivas, sin impedir la validación final. La prueba real de Kokoro generó WAV PCM_16 válido a 24 kHz (`audio/wav`, 157244 bytes) y el endpoint de voz devolvió `audio_present=true` y `audio_content_type=audio/wav` usando `TUTOR_TTS_PROVIDER=kokoro`.

Criterio de persistencia: el agregado y el repositorio guardan únicamente el JSON textual de `oral_exercise`; no se persisten audios.

## Log

### L1
si papá, De hecho ese es el corazón del proyecto. De igual no te olvides de todo esto nuevo irlo documentando donde corresponda como nuevos slices o como quieras

### L2
La exploración confirmó que el estado actual solo persiste sesiones y mensajes, y que el análisis de voz únicamente devuelve transcript y feedback genérico. Se decidió agregar un agregado textual `OralExercise` asociado uno-a-uno a la sesión, con `objective`, `expected_text`, `status`, `next_step` y una colección de intentos textuales; el audio crudo y el audio sintetizado permanecen fuera de persistencia. El feedback estructurado detallado queda como texto en esta primera evolución para no inventar requisitos adicionales.

### L3
La implementación agregó generación contextual, evaluación posterior contra `expected_text`, próximo paso pedagógico, migración JSON, mapeo transaccional, API y clientes web/Flutter. Las pruebas unitarias del flujo de segundo intento pasan; la validación real confirmó el primer turno completo y dejó como pendiente exponer/verificar públicamente los intentos recuperados en la respuesta de sesión.

### L4
El proveedor devolvió el JSON del ejercicio dentro de un bloque Markdown `json`, aunque el prompt solicitaba JSON directo. Se agregó extracción tolerante en `backend/src/tutor/application/oral_exercise.py`, con pruebas unitarias para JSON directo, bloque cercado y texto inválido. El entorno reconstruido volvió a responder el ejercicio real correctamente; dos turnos consecutivos conservaron feedback y siguiente paso, y la persistencia SQLite registró un intento textual sin audio.

### L5
El usuario indicó: "pero no me habla como antes, si que me de el feedback hablado es sumamente imporrtante para poder oir donde me equivoque en las pronunciaciones". Se conservó el contrato opcional de audio del backend y se agregó en `frontend-web/src/pages/index.astro` un control explícito para reproducir nuevamente el feedback cuando el navegador bloquee la reproducción automática. El audio se conserva solo en memoria del navegador; no se persiste.

### L6
El diagnóstico real confirmó que Gemini TTS sí responde con audio WAV dentro de `steps[].content[]`; el gateway fue adaptado para extraer esa variante y las pruebas unitarias pasan. La prueba directa del gateway produjo audio (`audio/wav`), pero el endpoint de voz devolvió temporalmente `audio_present=false` porque Gemini respondió HTTP 429 (límite de solicitudes). El fallback textual se conserva correctamente y el motivo queda registrado sin exponer secretos.

### L7
Se incorporó Kokoro como proveedor local principal de síntesis. La imagen instala `espeak-ng` y PyTorch CPU 2.6, requisito de la versión actual de Kokoro; el adaptador carga el pipeline de forma diferida, genera WAV PCM_16 a 24 kHz en memoria y no persiste audio. La configuración usa `TUTOR_TTS_PROVIDER=kokoro`, `TUTOR_KOKORO_LANGUAGE=a` y `TUTOR_KOKORO_VOICE=af_heart`. Se agregó una prueba unitaria del adaptador y queda pendiente la validación real de síntesis dentro del contenedor después de reconstruir la imagen.

### L8
La imagen reconstruida con PyTorch 2.6 CPU permitió cargar Kokoro y generar un WAV válido (`audio/wav`, 157244 bytes, mono, PCM_16, 24000 Hz). La prueba real del endpoint autenticado creó una sesión, transcribió el audio generado y devolvió `audio_present=true` y `audio_content_type=audio/wav`. El modelo descargó `en_core_web_sm` durante la primera ejecución; las advertencias de Hugging Face y PyTorch no impidieron el flujo. El work unit quedó en el commit `78f7940`; por superar el tamaño orientativo de 400 líneas acumuladas desde `main`, este commit se considera un límite de slice local y no una propuesta de publicación.
