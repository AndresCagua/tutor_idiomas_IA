# Cliente mobile del tutor de inglés

Cliente Flutter container-ready para el contrato HTTP de `backend/`. El token se mantiene únicamente en memoria: no se guarda en preferencias, disco ni logs.

## Desarrollo

```bash
flutter pub get
flutter run --dart-define=BACKEND_URL=http://10.0.2.2:<PUERTO_BACKEND> --dart-define=ALLOW_INSECURE_LAN_HTTP=true
```

El puerto publicado se asigna dinámicamente al arrancar el entorno; sustituye `<PUERTO_BACKEND>` por el puerto que muestre ese arranque. La aplicación solicita el token al ejecutarse y lo conserva únicamente en memoria (no uses `--dart-define` para secretos). En un dispositivo físico, usa una URL HTTPS. HTTP para una IP LAN solo se permite explícitamente con `--dart-define=ALLOW_INSECURE_LAN_HTTP=true` durante desarrollo local. El backend espera `Authorization: Bearer <token>` y expone la instancia mediante `X-Backend-Instance` en `/health`.

Si faltan las plataformas nativas en un checkout limpio, genéralas antes de ejecutar:

```bash
flutter create --platforms=android,ios .
```

## Contenedor

```bash
docker build -t tutor-mobile .
docker run --rm tutor-mobile
```

El contenedor ejecuta análisis estático y pruebas. El empaquetado final para Android/iOS requiere las herramientas de plataforma del entorno correspondiente.

## Flujo incluido

- Lista y creación de sesiones por objetivo y nivel.
- Detalle de sesión y conversación escrita (fallback).
- Adaptador y UI push-to-talk preparados para turnos de voz: el contrato usa
  `multipart/form-data` en `/api/v1/sessions/{session_id}/voice-turns` y muestra
  transcripción, feedback de fluidez y audio TTS cuando existe.

### Estado de voz móvil

La app usa `record` para capturar turnos push-to-talk en M4A y `audioplayers`
para reproducir el audio TTS devuelto. Solicita el permiso del micrófono en
runtime y mantiene la implementación detrás de `VoiceAudioService`; la ruta
escrita permanece disponible como fallback. La variante web/test conserva un
adaptador sin acceso nativo.
- Corrección del último mensaje.
- Generación y evaluación de ejercicios de vocabulario y gramática.
- Estados de carga, vacío y error, con navegación entre sesiones, conversación y práctica.

Los textos de interfaz y comentarios están en español; los ejemplos de aprendizaje permanecen en inglés.
