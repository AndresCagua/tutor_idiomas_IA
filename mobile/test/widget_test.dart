import 'package:flutter_test/flutter_test.dart';
import 'package:tutor_idiomas_mobile/core/api_client.dart';
import 'package:tutor_idiomas_mobile/main.dart';

class EmptyTransport implements HttpTransport {
  @override
  Future<HttpResponse> send(Uri uri,
      {required String method,
      required Map<String, String> headers,
      String? body}) async {
    if (uri.path == '/health') {
      return const HttpResponse(200, '{}', {'X-Backend-Instance': 'test'});
    }
    return const HttpResponse(200, '[]', {});
  }
}

void main() {
  testWidgets('muestra el estado vacío y permite iniciar una sesión',
      (tester) async {
    await tester.pumpWidget(TutorApp(
        api: ApiClient(
            baseUrl: 'http://localhost:8000',
            token: 'token',
            transport: EmptyTransport())));
    await tester.pumpAndSettle();
    expect(find.text('No sessions yet. Start a practice session.'),
        findsOneWidget);
    expect(find.text('New session'), findsOneWidget);
    await tester.tap(find.text('New session'));
    await tester.pumpAndSettle();
    expect(find.text('New English session'), findsOneWidget);
    expect(find.text('Create'), findsOneWidget);
  });
}
