import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:tutor_idiomas_mobile/core/api_client.dart';
import 'package:tutor_idiomas_mobile/core/config.dart';

class FakeTransport implements HttpTransport {
  final calls = <String>[];
  @override
  Future<HttpResponse> send(Uri uri,
      {required String method,
      required Map<String, String> headers,
      String? body}) async {
    calls.add('$method ${uri.path} '
        '${headers['Authorization'] ?? 'without-token'} '
        '${headers['X-Backend-Instance'] ?? 'without-instance'}');
    if (uri.path == '/health') {
      return const HttpResponse(200, '{}', {'X-Backend-Instance': 'run-1'});
    }
    if (uri.path == '/api/v1/sessions') {
      return HttpResponse(
          200,
          jsonEncode([
            {
              'id': 's1',
              'goal': 'conversation',
              'level': 'B1',
              'created_at': '2026-01-01T00:00:00Z'
            }
          ]),
          {});
    }
    return const HttpResponse(404, '{"detail":"Not found."}', {});
  }
}

void main() {
  test('rechaza backend HTTP que no sea loopback y permite opt-in de LAN', () {
    expect(
        () => ApiClient(
            baseUrl: 'http://192.168.1.10:8000',
            token: 'secret',
            transport: FakeTransport()),
        throwsFormatException);
    expect(() => validateBackendUri('http://192.168.1.10:8000'),
        throwsFormatException);
    expect(
        validateBackendUri('http://192.168.1.10:8000',
                allowInsecureLanHttp: true)
            .host,
        '192.168.1.10');
    expect(validateBackendUri('https://api.example.test').scheme, 'https');
  });

  test('lista sesiones verificando instancia y enviando token solo a la API',
      () async {
    final transport = FakeTransport();
    final result = await ApiClient(
            baseUrl: 'http://localhost:8000/',
            token: 'secret',
            transport: transport)
        .listSessions();
    expect(result.single.id, 's1');
    expect(transport.calls, [
      'GET /health without-token without-instance',
      'GET /api/v1/sessions Bearer secret run-1'
    ]);
  });

  test('rechaza cambio de instancia antes de enviar el bearer', () async {
    final transport = _ChangingTransport();
    final api = ApiClient(
        baseUrl: 'http://localhost:8000',
        token: 'secret',
        transport: transport);
    await api.listSessions();
    expect(() => api.listSessions(),
        throwsA(isA<ApiException>().having((e) => e.status, 'status', 503)));
    await Future<void>.delayed(Duration.zero);
    expect(transport.apiCalls, 1);
  });
}

class _ChangingTransport extends FakeTransport {
  int healthCalls = 0;
  int apiCalls = 0;
  @override
  Future<HttpResponse> send(Uri uri,
      {required String method,
      required Map<String, String> headers,
      String? body}) async {
    if (uri.path == '/health') {
      return HttpResponse(
          200, '{}', {'X-Backend-Instance': 'run-${++healthCalls}'});
    }
    apiCalls++;
    return super.send(uri, method: method, headers: headers, body: body);
  }
}
