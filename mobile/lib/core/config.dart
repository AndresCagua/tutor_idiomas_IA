/// Configuración efímera del cliente; el token nunca se persiste.
class AppConfig {
  const AppConfig({required this.baseUrl, required this.token});

  factory AppConfig.fromEnvironment() => AppConfig(
        baseUrl: const String.fromEnvironment(
          'BACKEND_URL',
          defaultValue: 'http://localhost:8000',
        ),
        token: const String.fromEnvironment('ACCESS_TOKEN'),
      );

  final String baseUrl;
  final String token;
}
