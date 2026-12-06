# Cliente web

Cliente mínimo de Astro + TypeScript para practicar inglés desde el navegador. Consume el contrato HTTP existente del backend: sesiones, conversación escrita y turnos hablados. Las vistas de corrección y ejercicios quedan preparadas como estados de navegación hasta que esos endpoints formen parte del contrato disponible.

## Práctica hablada

Dentro de una sesión, mantén pulsado **Mantener para hablar** para conceder permiso y grabar con `MediaRecorder`. Al soltar, el navegador envía el Blob como `multipart/form-data` a `POST /api/v1/sessions/{session_id}/voice-turns` usando el mismo bearer token que las sesiones. La interfaz muestra la transcripción y la corrección de fluidez, y reproduce el audio del tutor cuando el backend lo devuelve. Si el micrófono, el permiso o la síntesis no están disponibles, la conversación escrita sigue disponible como fallback. El audio crudo no se guarda en el navegador ni en el cliente.

## Desarrollo

Requisitos: Node.js 20 o superior y el backend levantado. Desde esta carpeta:

```bash
npm install
export PUBLIC_API_BASE_URL="http://localhost:8000"
npm run dev
```

`PUBLIC_API_BASE_URL` debe ser la URL que imprima `scripts/start-local.sh` en cada arranque; no se fija ningún puerto en el código. Para el servidor Astro de desarrollo, configurá `TUTOR_FRONTEND_ORIGINS=http://localhost:4321` en el backend. Si Astro usa otro puerto, por ejemplo `4322`, configurá `TUTOR_FRONTEND_ORIGINS=http://localhost:4322` (o una lista separada por comas); en Compose se agrega automáticamente el origen dinámico publicado y `http://localhost:4321`. El token se ingresa en el formulario de la aplicación y se conserva únicamente en la memoria de la pestaña; no se incorpora a la imagen, a los assets generados, al historial ni a `localStorage`. No guardes tokens en archivos versionados ni agregues `.env` al repositorio.

## Checks

```bash
npm test
npm run build
```

El cliente muestra estados de carga, error y vacío, y mantiene el acceso HTTP en `src/lib/api.ts` para poder probarlo sin red. El backend requiere `Authorization: Bearer <token>` y el token debe corresponder a una entrada de `TUTOR_ACCESS_TOKENS`.
