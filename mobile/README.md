# Cliente mobile del tutor de inglés

Cliente Flutter container-ready para el contrato HTTP de `backend/`. El token se mantiene únicamente en memoria: no se guarda en preferencias, disco ni logs.

## Desarrollo

```bash
flutter pub get
flutter run --dart-define=BACKEND_URL=http://10.0.2.2:8000 --dart-define=ACCESS_TOKEN=local-token
```

En un dispositivo físico, reemplaza `BACKEND_URL` por la URL publicada por el arranque del entorno. El backend espera `Authorization: Bearer <token>` y expone la instancia mediante `X-Backend-Instance` en `/health`.

## Contenedor

```bash
docker build -t tutor-mobile .
docker run --rm tutor-mobile
```

El contenedor ejecuta análisis estático y pruebas. El empaquetado final para Android/iOS requiere las herramientas de plataforma del entorno correspondiente.

## Flujo incluido

- Lista y creación de sesiones por objetivo y nivel.
- Detalle de sesión y conversación escrita.
- Corrección del último mensaje.
- Generación y evaluación de ejercicios de vocabulario y gramática.
- Estados de carga, vacío y error, con navegación entre sesiones, conversación y práctica.

Los textos de interfaz y comentarios están en español; los ejemplos de aprendizaje permanecen en inglés.
