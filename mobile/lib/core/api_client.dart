import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'models.dart';

class ApiException implements Exception {
  const ApiException(this.status, this.message);
  final int status;
  final String message;
  @override
  String toString() => message;
}

abstract interface class HttpTransport {
  Future<HttpResponse> send(Uri uri,
      {required String method,
      required Map<String, String> headers,
      String? body});
}

abstract interface class MultipartHttpTransport {
  Future<HttpResponse> sendMultipart(Uri uri,
      {required Map<String, String> headers,
      required List<int> audio,
      required String filename,
      required String contentType,
      String? language});
}

class HttpResponse {
  const HttpResponse(this.statusCode, this.body, this.headers);
  final int statusCode;
  final String body;
  final Map<String, String> headers;
}

class IoHttpTransport implements HttpTransport, MultipartHttpTransport {
  IoHttpTransport({this.timeout = const Duration(seconds: 15)});
  final Duration timeout;

  @override
  Future<HttpResponse> send(Uri uri,
      {required String method,
      required Map<String, String> headers,
      String? body}) async {
    final client = HttpClient();
    try {
      // El timeout cubre apertura, close y la lectura completa del body.
      return await _send(client, uri, method, headers, body).timeout(timeout);
    } on TimeoutException {
      throw const ApiException(408, 'El backend tardó demasiado en responder.');
    } finally {
      client.close(force: true);
    }
  }

  @override
  Future<HttpResponse> sendMultipart(Uri uri,
      {required Map<String, String> headers,
      required List<int> audio,
      required String filename,
      required String contentType,
      String? language}) async {
    final boundary = 'tutor-${DateTime.now().microsecondsSinceEpoch}';
    final requestHeaders = <String, String>{
      ...headers,
      'Content-Type': 'multipart/form-data; boundary=$boundary',
    };
    final body = <int>[];
    void write(String value) => body.addAll(utf8.encode(value));
    if (language != null) {
      write(
          '--$boundary\r\nContent-Disposition: form-data; name="language"\r\n\r\n$language\r\n');
    }
    write(
        '--$boundary\r\nContent-Disposition: form-data; name="audio"; filename="$filename"\r\nContent-Type: $contentType\r\n\r\n');
    body.addAll(audio);
    write('\r\n--$boundary--\r\n');
    // El túnel HTTPS puede rechazar uploads chunked; declarar el tamaño evita
    // que el servidor espere un cierre de stream que nunca llega.
    requestHeaders['Content-Length'] = body.length.toString();
    final client = HttpClient();
    try {
      return await _sendBytes(client, uri, 'POST', requestHeaders, body)
          .timeout(timeout);
    } on TimeoutException {
      throw const ApiException(408, 'El backend tardó demasiado en responder.');
    } finally {
      client.close(force: true);
    }
  }

  Future<HttpResponse> _send(HttpClient client, Uri uri, String method,
          Map<String, String> headers, String? body) =>
      _sendBytes(client, uri, method, headers,
          body == null ? null : utf8.encode(body));

  Future<HttpResponse> _sendBytes(HttpClient client, Uri uri, String method,
      Map<String, String> headers, List<int>? body) async {
    final request = await client.openUrl(method, uri);
    headers.forEach(request.headers.set);
    if (body != null) request.add(body);
    final response = await request.close();
    final responseHeaders = <String, String>{};
    response.headers
        .forEach((key, values) => responseHeaders[key] = values.join(','));
    final responseBody = await response.transform(utf8.decoder).join();
    return HttpResponse(response.statusCode, responseBody, responseHeaders);
  }
}

class ApiClient {
  ApiClient(
      {required String baseUrl,
      required this.token,
      HttpTransport? transport,
      this.timeout = const Duration(seconds: 60),
      bool allowInsecureLanHttp = false})
      : _baseUrl = _validatedBaseUrl(baseUrl, allowInsecureLanHttp),
        _transport = transport ?? IoHttpTransport(timeout: timeout);
  final String token;
  final Duration timeout;
  final String _baseUrl;
  final HttpTransport _transport;
  String? _backendInstance;

  static String _validatedBaseUrl(String value, bool allowInsecureLanHttp) {
    final uri = Uri.tryParse(value);
    if (uri == null ||
        uri.host.isEmpty ||
        uri.path.isNotEmpty && uri.path != '/') {
      throw const FormatException('La URL del backend no es válida.');
    }
    final loopback =
        uri.host == 'localhost' || uri.host == '127.0.0.1' || uri.host == '::1';
    if (uri.scheme != 'https' &&
        !(uri.scheme == 'http' && loopback) &&
        !(uri.scheme == 'http' && allowInsecureLanHttp)) {
      throw const FormatException(
          'El backend debe usar HTTPS; HTTP solo está permitido para loopback o con opt-in explícito de LAN.');
    }
    return uri
        .replace(path: uri.path == '/' ? '' : uri.path)
        .toString()
        .replaceFirst(RegExp(r'/$'), '');
  }

  Future<HttpResponse> _send(Uri uri,
          {required String method,
          required Map<String, String> headers,
          String? body}) =>
      _transport
          .send(uri, method: method, headers: headers, body: body)
          .timeout(timeout,
              onTimeout: () => throw const ApiException(
                  408, 'El backend tardó demasiado en responder.'));

  Future<T> _request<T>(String path, T Function(dynamic) decode,
      {String method = 'GET', Object? body}) async {
    final health = await _send(Uri.parse('$_baseUrl/health'),
        method: 'GET', headers: {'Accept': 'application/json'});
    final instance = health.headers.entries
        .firstWhere((entry) => entry.key.toLowerCase() == 'x-backend-instance',
            orElse: () => const MapEntry('', ''))
        .value;
    if (health.statusCode < 200 ||
        health.statusCode >= 300 ||
        instance.isEmpty) {
      throw const ApiException(
          503, 'No se pudo verificar la instancia del backend.');
    }
    if (_backendInstance != null && _backendInstance != instance) {
      throw const ApiException(503,
          'La instancia del backend cambió; se rechazó la solicitud por seguridad.');
    }
    _backendInstance = instance;
    final response = await _send(Uri.parse('$_baseUrl$path'),
        method: method,
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $token',
          'X-Backend-Instance': instance
        },
        body: body == null ? null : jsonEncode(body));
    if (response.statusCode < 200 || response.statusCode >= 300) {
      var message =
          'No se pudo completar la solicitud (${response.statusCode}).';
      try {
        final json = jsonDecode(response.body) as Map<String, dynamic>;
        message = (json['detail'] is String
                ? json['detail'] as String
                : (json['error'] as Map?)?['message'] as String?) ??
            message;
      } catch (_) {}
      throw ApiException(response.statusCode, message);
    }
    return decode(jsonDecode(response.body));
  }

  Future<List<SessionSummary>> listSessions() => _request(
      '/api/v1/sessions',
      (json) =>
          (json as List).map((item) => SessionSummary.fromJson(item)).toList());
  Future<Session> getSession(String id) =>
      _request('/api/v1/sessions/$id', (json) => Session.fromJson(json));
  Future<Session> createSession(PracticeGoal goal, String level) =>
      _request('/api/v1/sessions', (json) => Session.fromJson(json),
          method: 'POST', body: {'goal': goalToJson(goal), 'level': level});
  Future<Session> sendMessage(String id, String content) => _request(
      '/api/v1/sessions/$id/messages', (json) => Session.fromJson(json),
      method: 'POST', body: {'content': content});
  Future<Correction> correctLastMessage(String id) => _request(
      '/api/v1/sessions/$id/corrections', (json) => Correction.fromJson(json),
      method: 'POST');
  Future<Exercise> generateExercise(ExerciseType type, String level) =>
      _request('/api/v1/exercises', (json) => Exercise.fromJson(json),
          method: 'POST', body: {'type': type.name, 'level': level});
  Future<Evaluation> evaluateExercise(String id, String answer) => _request(
      '/api/v1/exercises/$id/answers', (json) => Evaluation.fromJson(json),
      method: 'POST', body: {'answer': answer});

  Future<VoiceTurn> uploadVoiceTurn(String id,
      {required List<int> audio,
      required String filename,
      required String contentType,
      String? language}) async {
    final transport = _transport;
    if (transport is! MultipartHttpTransport) {
      throw const ApiException(
          501, 'El transporte configurado no admite audio multipart.');
    }
    final health = await _send(Uri.parse('$_baseUrl/health'),
        method: 'GET', headers: {'Accept': 'application/json'});
    final instance = health.headers.entries
        .firstWhere((entry) => entry.key.toLowerCase() == 'x-backend-instance',
            orElse: () => const MapEntry('', ''))
        .value;
    if (health.statusCode < 200 ||
        health.statusCode >= 300 ||
        instance.isEmpty) {
      throw const ApiException(
          503, 'No se pudo verificar la instancia del backend.');
    }
    if (_backendInstance != null && _backendInstance != instance) {
      throw const ApiException(503,
          'La instancia del backend cambió; se rechazó la solicitud por seguridad.');
    }
    _backendInstance = instance;
    final voiceUri = Uri.parse('$_baseUrl/api/v1/sessions/$id/voice-turns')
        .replace(
            queryParameters: language == null ? null : {'language': language});
    final response = await (transport as MultipartHttpTransport)
        .sendMultipart(voiceUri,
            headers: {
              'Accept': 'application/json',
              'Authorization': 'Bearer $token',
              'X-Backend-Instance': instance,
            },
            audio: audio,
            filename: filename,
            contentType: contentType)
        .timeout(timeout,
            onTimeout: () => throw const ApiException(
                408, 'El backend tardó demasiado en responder.'));
    if (response.statusCode < 200 || response.statusCode >= 300) {
      var message = 'No se pudo enviar el audio (${response.statusCode}).';
      try {
        final json = jsonDecode(response.body) as Map<String, dynamic>;
        if (json['detail'] is String) {
          message = json['detail'] as String;
        }
      } catch (_) {}
      throw ApiException(response.statusCode, message);
    }
    return VoiceTurn.fromJson(
        jsonDecode(response.body) as Map<String, dynamic>);
  }
}
