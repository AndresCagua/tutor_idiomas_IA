# Feature: paridad funcional web y APK móvil
Trasladar a Flutter las funcionalidades disponibles en la web, configurar el APK de prueba contra el túnel HTTPS indicado y validar la conectividad sin exponer secretos ni persistir audio.

## Specs

### S1 — Paridad funcional móvil
> "ahora aplica todo lo de la web a la app mobil para probar"

La app móvil debe ofrecer el flujo funcional equivalente de la web: sesiones, conversación escrita, práctica hablada push-to-talk, feedback, reproducción de audio y navegación de práctica.

### S2 — APK contra túnel HTTPS
> "me creas una apk pero apuntando a esta direccion que ya fowardee el puerto del back \"https://b4k9k4wm-18000.use2.devtunnels.ms/\""

El APK de prueba debe apuntar a la URL HTTPS indicada mediante configuración de build, sin introducir la URL como secreto ni requerir cambios manuales posteriores.

### S3 — Validación de dirección
> "con todo prueba la dirección"

La dirección configurada debe probarse mediante `/health` y mediante al menos una operación autenticada del cliente móvil cuando el entorno lo permita.

### S4 — Privacidad y fallback
El audio debe conservarse solo temporalmente durante la captura/envío y los fallos de micrófono, red o TTS deben mostrar un fallback entendible.

## Tasks
- T1 [S1] Comparar y completar paridad de experiencia Flutter — route: inline — commit: pendiente
- T2 [S2] Configurar build APK con URL HTTPS del túnel — route: inline — commit: pendiente
- T3 [S3-S4] Probar túnel, app y flujo oral — route: inline — commit: pendiente
- T4 [S1-S4] Documentar y validar entrega local — route: inline — commit: pendiente

## Log

### L1
ahora aplica todo lo de la web a la app mobil para probar y me creas una apk pero apuntando a esta direccion que ya fowardee el puerto del back "https://b4k9k4wm-18000.use2.devtunnels.ms/" con todo prueba la dirección

### L2
La exploración confirmó que Flutter ya implementa sesiones, conversación escrita, corrección, ejercicios, push-to-talk y reproducción nativa. La web mantiene tabs de corrección y ejercicios como navegación futura, mientras Flutter ya expone esas acciones en la conversación. La URL HTTPS del túnel debe validarse; el explorador no pudo comprobarla por restricciones de red, por lo que se probará directamente desde la sesión principal. El APK existente usa firma de debug y se tratará como artefacto de prueba, no como APK de producción.

### L3
Se completó la paridad práctica del flujo móvil: se muestran fechas en la lista de sesiones, el push-to-talk móvil exige pulsación prolongada y el feedback hablado puede reproducirse manualmente desde un botón. `flutter analyze` y `flutter test` pasan. El túnel `https://b4k9k4wm-18000.use2.devtunnels.ms/` respondió `/health` con `{"status":"ok"}` y `GET /api/v1/sessions` autenticado devolvió 34 sesiones. El APK debug fue construido con `--dart-define=BACKEND_URL=https://b4k9k4wm-18000.use2.devtunnels.ms/` en `mobile/build/app/outputs/flutter-apk/app-debug.apk`, tamaño 139 MB y SHA-256 `9c3ae1a062c6bf212c3e5b805d59c773551a4c32fafb120dcd21eb1bf13175ec`. No había dispositivo Android conectado, por lo que la instalación y la interacción táctil quedan pendientes de probar en un teléfono o emulador.
