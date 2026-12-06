/// Configuración efímera del cliente; el token nunca se persiste.
class AppConfig {
  const AppConfig(
      {required this.baseUrl,
      this.token = '',
      this.allowInsecureLanHttp = false});

  factory AppConfig.fromEnvironment() => AppConfig(
        baseUrl: const String.fromEnvironment('BACKEND_URL',
            defaultValue: 'http://localhost:8000'),
        allowInsecureLanHttp: const bool.fromEnvironment(
            'ALLOW_INSECURE_LAN_HTTP',
            defaultValue: false),
      );

  final String baseUrl;
  final String token;
  final bool allowInsecureLanHttp;

  Uri get validatedBaseUri =>
      validateBackendUri(baseUrl, allowInsecureLanHttp: allowInsecureLanHttp);
}

Uri validateBackendUri(String value, {bool allowInsecureLanHttp = false}) {
  final uri = Uri.tryParse(value);
  if (uri == null ||
      uri.host.isEmpty ||
      uri.path.isNotEmpty && uri.path != '/') {
    throw const FormatException('La URL del backend no es válida.');
  }
  final loopback =
      uri.host == 'localhost' || uri.host == '127.0.0.1' || uri.host == '::1';
  final secure = uri.scheme == 'https';
  if (!secure &&
      !(uri.scheme == 'http' && loopback) &&
      !(uri.scheme == 'http' && allowInsecureLanHttp)) {
    throw const FormatException(
        'El backend debe usar HTTPS; HTTP solo está permitido para loopback o con opt-in explícito de LAN.');
  }
  return uri;
}
