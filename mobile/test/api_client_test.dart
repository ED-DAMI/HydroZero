import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mobile/app_strings.dart';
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

  test(
    'accepts empty and new model catalogs without identifier assumptions',
    () async {
      final client = ApiClient(
        'http://localhost:8000',
        client: MockClient((request) async {
          expect(request.url.path, '/models');
          return http.Response(
            '{"models":['
            '{"id":"vit/walid-v2","name":"Walid Reader",'
            '"architecture":"ViT multi-head",'
            '"capabilities":["five_digit_reading","grad_cam"],'
            '"output_lengths":[5,6]},'
            '{"id":"wheel-as-mae","name":"Wheel CNN"}]}',
            200,
          );
        }),
      );

      final models = await client.getModels();

      expect(models, hasLength(2));
      expect(models.first.id, 'vit/walid-v2');
      expect(models.first.architecture, 'ViT multi-head');
      expect(models.first.capabilities, ['five_digit_reading', 'grad_cam']);
      expect(models.first.outputLengths, [5, 6]);
      expect(models.last.capabilities, isEmpty);
      client.close();

      final emptyClient = ApiClient(
        'http://localhost:8000',
        client: MockClient((_) async => http.Response('{"models":[]}', 200)),
      );
      expect(await emptyClient.getModels(), isEmpty);
      emptyClient.close();
    },
  );

  test(
    'rejects duplicate catalog identifiers instead of ambiguous selection',
    () async {
      final client = ApiClient(
        'http://localhost:8000',
        client: MockClient(
          (_) async => http.Response(
            '{"models":['
            '{"id":"reader-a","name":"First"},'
            '{"id":"reader-a","name":"Second"}]}',
            200,
          ),
        ),
      );

      await expectLater(client.getModels(), throwsFormatException);
      client.close();
    },
  );

  test('sends multipart image and parses prediction metadata', () async {
    final client = ApiClient(
      'http://localhost:8000',
      client: MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/predict');
        final body = String.fromCharCodes(request.bodyBytes);
        expect(body, contains('name="model"'));
        expect(body, contains('reader-a'));
        expect(body, contains('filename="meter.jpg"'));
        expect(body, contains('name="file"'));
        expect(body.toLowerCase(), contains('content-type: image/jpeg'));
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

  test(
    'preserves a valid six-digit ViT output and full model metadata',
    () async {
      const model = ModelOption(
        id: 'vit_multihead_5_6_s42',
        name: 'ViT Multi-head (5/6 digits)',
        outputLengths: [5, 6],
        capabilities: ['five_digit', 'six_digit', 'raw_six_position_scores'],
      );
      final client = ApiClient(
        'http://localhost:8000',
        client: MockClient(
          (_) async => http.Response(
            '{"text":"123456","confidence":0.7,"duration_ms":50,'
            '"digit_confidences":[0.8,0.7,0.6,0.8,0.7,0.6],'
            '"score_semantics":"uncalibrated model score",'
            '"model_output":{"raw_characters":"123456",'
            '"class_indices":[1,2,3,4,5,6]}}',
            200,
          ),
        ),
      );

      final result = await client.predict(
        imageBytes: Uint8List.fromList([1, 2, 3]),
        model: model,
      );

      expect(result.text, '123456');
      expect(result.positionScores, [0.8, 0.7, 0.6, 0.8, 0.7, 0.6]);
      expect(result.modelOutput?['raw_characters'], '123456');
      expect(result.scoreSemantics, 'uncalibrated model score');
      client.close();
    },
  );

  test(
    'preserves unknown backend model ids and accepts missing optional scores',
    () async {
      final model = const ModelOption(
        id: 'reader/new-architecture-7',
        name: 'New reader',
      );
      final client = ApiClient(
        'http://localhost:8000',
        client: MockClient((request) async {
          final body = String.fromCharCodes(request.bodyBytes);
          expect(body, contains('name="model"'));
          expect(body, contains(model.id));
          return http.Response('{"text":"00029"}', 200);
        }),
      );

      final prediction = await client.predict(
        imageBytes: Uint8List.fromList([1, 2]),
        model: model,
      );

      expect(prediction.text, '00029');
      expect(prediction.model.id, 'reader/new-architecture-7');
      expect(prediction.confidence, isNull);
      expect(prediction.durationMs, isNull);
      client.close();
    },
  );

  test('maps unavailable model responses to a model-specific error', () async {
    final client = ApiClient(
      'http://localhost:8000',
      client: MockClient(
        (_) async => http.Response('{"detail":"unknown model"}', 404),
      ),
    );

    await expectLater(
      client.predict(
        imageBytes: Uint8List.fromList([1]),
        model: const ModelOption(id: 'missing-model', name: 'Missing'),
      ),
      throwsA(
        isA<ApiException>().having(
          (error) => error.message,
          'message',
          AppStrings.modelUnavailable,
        ),
      ),
    );
    client.close();
  });

  test(
    'does not label a missing catalog endpoint as a missing model',
    () async {
      final client = ApiClient(
        'http://localhost:8000',
        client: MockClient((_) async => http.Response('not found', 404)),
      );

      await expectLater(
        client.getModels(),
        throwsA(
          isA<ApiException>().having(
            (error) => error.message,
            'message',
            AppStrings.invalidResponse,
          ),
        ),
      );
      client.close();
    },
  );

  test('retains FastAPI image rejection diagnostics', () async {
    final client = ApiClient(
      'http://localhost:8000',
      client: MockClient(
        (_) async => http.Response(
          '{"detail":"Format d\'image non pris en charge."}',
          415,
          headers: {'content-type': 'application/json'},
        ),
      ),
    );

    await expectLater(
      client.predict(
        imageBytes: Uint8List.fromList([0xff, 0xd8, 0xff]),
        model: const ModelOption(id: 'crnn_ctc_56', name: 'CRNN CTC 56'),
      ),
      throwsA(
        isA<ApiException>()
            .having((error) => error.statusCode, 'statusCode', 415)
            .having(
              (error) => error.serverDetail,
              'serverDetail',
              "Format d'image non pris en charge.",
            )
            .having(
              (error) => error.message,
              'message',
              AppStrings.unsupportedImage,
            ),
      ),
    );
    client.close();
  });

  test(
    'maps server errors and connection failures without fake responses',
    () async {
      final serverErrorClient = ApiClient(
        'http://localhost:8000',
        client: MockClient((_) async => http.Response('failure', 503)),
      );
      await expectLater(
        serverErrorClient.predict(
          imageBytes: Uint8List.fromList([1]),
          model: const ModelOption(id: 'reader-a', name: 'Reader A'),
        ),
        throwsA(
          isA<ApiException>().having(
            (error) => error.message,
            'message',
            AppStrings.serverError,
          ),
        ),
      );
      serverErrorClient.close();

      expect(
        apiErrorMessage(http.ClientException('offline')),
        AppStrings.serverUnreachable,
      );
    },
  );

  test('rejects malformed prediction responses', () async {
    final client = ApiClient(
      'http://localhost:8000',
      client: MockClient((_) async => http.Response('{"text":123}', 200)),
    );

    await expectLater(
      client.predict(
        imageBytes: Uint8List.fromList([1]),
        model: const ModelOption(id: 'reader-a', name: 'Lecteur A'),
      ),
      throwsFormatException,
    );
    client.close();
  });
}
