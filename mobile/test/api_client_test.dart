import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mobile/api_client.dart';
import 'package:mobile/models.dart';

void main() {
  test('loads model options from the configured API path', () async {
    final client = ApiClient(
      'http://localhost:8000/v1/',
      client: MockClient((request) async {
        expect(request.method, 'GET');
        expect(request.url.path, '/v1/models');
        return http.Response(
          '{"models":[{"id":"reader-a","name":"Lecteur A"}]}',
          200,
        );
      }),
    );

    expect(await client.getModels(), [
      const ModelOption(id: 'reader-a', name: 'Lecteur A'),
    ]);
    client.close();
  });

  test('sends multipart image and parses prediction metadata', () async {
    final client = ApiClient(
      'http://localhost:8000',
      client: MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/predict');
        expect(
          request.headers['content-type'],
          startsWith('multipart/form-data'),
        );
        return http.Response(
          '{"text":"00123","confidence":0.98,"duration_ms":120}',
          200,
        );
      }),
    );
    const model = ModelOption(id: 'reader-a', name: 'Lecteur A');

    final result = await client.predict(
      imageBytes: Uint8List.fromList([1, 2, 3]),
      model: model,
    );

    expect(result.text, '00123');
    expect(result.confidence, 0.98);
    expect(result.durationMs, 120);
    expect(result.model, model);
    client.close();
  });

  test('rejects malformed prediction responses', () async {
    final client = ApiClient(
      'http://localhost:8000',
      client: MockClient((_) async => http.Response('{"text":"00123"}', 200)),
    );

    expect(
      () => client.predict(
        imageBytes: Uint8List.fromList([1]),
        model: const ModelOption(id: 'reader-a', name: 'Lecteur A'),
      ),
      throwsFormatException,
    );
    client.close();
  });
}
