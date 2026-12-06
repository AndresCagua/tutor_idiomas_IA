# Imagen reproducible para analizar y probar el cliente Flutter.
FROM ghcr.io/cirruslabs/flutter:stable
WORKDIR /app
COPY pubspec.yaml analysis_options.yaml ./
RUN flutter pub get
COPY . .
RUN flutter analyze && flutter test
CMD ["flutter", "test"]
