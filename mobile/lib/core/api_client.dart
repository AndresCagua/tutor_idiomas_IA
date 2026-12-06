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
  Future<HttpResponse> send(Uri uri, {required String method, required Map<String, String> headers, String? body});
}

class HttpResponse {
  const HttpResponse(this.statusCode, this.body, this.headers);
  final int statusCode;
  final String body;
  final Map<String, String> headers;
}

class IoHttpTransport implements HttpTransport {
  @override
  Future<HttpResponse> send(Uri uri, {required String method, required Map<String, String> headers, String? body}) async {
    final client = HttpClient();
    try {
      final request = await client.openUrl(method, uri);
      headers.forEach(request.headers.set);
      if (body != null) request.write(body);
      final response = await request.close();
      final responseHeaders = <String, String>{};
      response.headers.forEach((key, values) => responseHeaders[key] = values.join(','));
      return HttpResponse(response.statusCode, await response.transform(utf8.decoder).join(), responseHeaders);
    } finally {
      client.close(force: true);
    }
  }
}

class ApiClient {
  ApiClient({required String baseUrl, required this.token, HttpTransport? transport}) : _baseUrl = baseUrl.replaceFirst(RegExp(r'/$'), ''), _transport = transport ?? IoHttpTransport();
  final String token;
  final String _baseUrl;
  final HttpTransport _transport;
  String? _backendInstance;

  Future<T> _request<T>(String path, T Function(dynamic) decode, {String method = 'GET', Object? body}) async {
    final health = await _transport.send(Uri.parse('$_baseUrl/health'), method: 'GET', headers: {'Accept': 'application/json'});
    final instance = health.headers.entries.firstWhere((entry) => entry.key.toLowerCase() == 'x-backend-instance', orElse: () => const MapEntry('', '')).value;
    if (health.statusCode < 200 || health.statusCode >= 300 || instance.isEmpty) throw const ApiException(503, 'No se pudo verificar la instancia del backend.');
    if (_backendInstance != null && _backendInstance != instance) throw const ApiException(503, 'La instancia del backend cambió; se rechazó la solicitud por seguridad.');
    _backendInstance = instance;
    final response = await _transport.send(Uri.parse('$_baseUrl$path'), method: method, headers: {'Accept': 'application/json', 'Content-Type': 'application/json', 'Authorization': 'Bearer $token'}, body: body == null ? null : jsonEncode(body));
    if (response.statusCode < 200 || response.statusCode >= 300) {
      var message = 'No se pudo completar la solicitud (${response.statusCode}).';
      try {
        final json = jsonDecode(response.body) as Map<String, dynamic>;
        message = (json['detail'] is String ? json['detail'] as String : (json['error'] as Map?)?['message'] as String?) ?? message;
      } catch (_) {}
      throw ApiException(response.statusCode, message);
    }
    return decode(jsonDecode(response.body));
  }

  Future<List<SessionSummary>> listSessions() => _request('/api/v1/sessions', (json) => (json as List).map((item) => SessionSummary.fromJson(item)).toList());
  Future<Session> getSession(String id) => _request('/api/v1/sessions/$id', (json) => Session.fromJson(json));
  Future<Session> createSession(PracticeGoal goal, String level) => _request('/api/v1/sessions', (json) => Session.fromJson(json), method: 'POST', body: {'goal': goalToJson(goal), 'level': level});
  Future<Session> sendMessage(String id, String content) => _request('/api/v1/sessions/$id/messages', (json) => Session.fromJson(json), method: 'POST', body: {'content': content});
  Future<Correction> correctLastMessage(String id) => _request('/api/v1/sessions/$id/corrections', (json) => Correction.fromJson(json), method: 'POST');
  Future<Exercise> generateExercise(ExerciseType type, String level) => _request('/api/v1/exercises', (json) => Exercise.fromJson(json), method: 'POST', body: {'type': type.name, 'level': level});
  Future<Evaluation> evaluateExercise(String id, String answer) => _request('/api/v1/exercises/$id/answers', (json) => Evaluation.fromJson(json), method: 'POST', body: {'answer': answer});
}
