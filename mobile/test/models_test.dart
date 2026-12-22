import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:mobile/models.dart';

void main() {
  test('history round trip preserves actual-value verification', () {
    final entry = HistoryEntry(
      id: 'attempt-1',
      createdAt: DateTime.utc(2026, 12, 17),
      thumbnail: 'jpeg-data',
      sourceThumbnail: 'full-meter-jpeg-data',
      prediction: const PredictionResult(
        text: '001286',
        confidence: 0.9,
        durationMs: 120,
        model: ModelOption(
          id: 'vit_multihead_5_6_s42',
          name: 'ViT Multi-head (5/6 digits)',
          outputLengths: [5, 6],
        ),
        positionScores: [0.9, 0.9, 0.9, 0.9, 0.9, 0.9],
        scoreSemantics: 'Uncalibrated',
        modelOutput: {'raw_characters': '001286'},
      ),
      actualValue: '00123',
    );

    final restored = decodeHistory(encodeHistory([entry])).single;

    expect(restored.id, entry.id);
    expect(restored.thumbnail, entry.thumbnail);
    expect(restored.sourceThumbnail, entry.sourceThumbnail);
    expect(restored.prediction.text, '001286');
    expect(restored.actualValue, '00123');
    expect(restored.isVerified, isTrue);
    expect(restored.isCorrect, isFalse);
    expect(restored.prediction.model.outputLengths, [5, 6]);
    expect(restored.prediction.positionScores, [0.9, 0.9, 0.9, 0.9, 0.9, 0.9]);
    expect(restored.prediction.modelOutput?['raw_characters'], '001286');
  });

  test(
    'history remains readable when optional model fields were not stored',
    () {
      final restored = decodeHistory(
        jsonEncode([
          {
            'id': 'old-entry',
            'createdAt': '2026-12-18T12:00:00.000Z',
            'thumbnail': '',
            'text': '00029',
            'modelId': 'crnn_ctc_56',
            'modelName': 'CRNN CTC 56',
            'actualValue': '',
          },
        ]),
      ).single;

      expect(restored.prediction.text, '00029');
      expect(restored.prediction.confidence, isNull);
      expect(restored.prediction.durationMs, isNull);
      expect(restored.prediction.model.architecture, isNull);
      expect(restored.prediction.model.capabilities, isEmpty);
      expect(restored.prediction.model.outputLengths, [5]);
      expect(restored.sourceThumbnail, isNull);
    },
  );

  test('model comparison identifies only differing actual readings', () {
    const modelA = ModelOption(id: 'reader-a', name: 'Reader A');
    const modelB = ModelOption(id: 'reader-b', name: 'Reader B');
    const sameReading = [
      PredictionResult(
        text: '00029',
        confidence: null,
        durationMs: null,
        model: modelA,
      ),
      PredictionResult(
        text: '00029',
        confidence: 0.8,
        durationMs: 30,
        model: modelB,
      ),
    ];
    final disagreement = <PredictionResult>[
      sameReading.first,
      PredictionResult(
        text: '00028',
        confidence: null,
        durationMs: null,
        model: modelB,
      ),
    ];

    expect(predictionsDisagree(sameReading), isFalse);
    expect(predictionsDisagree(disagreement), isTrue);
    expect(predictionsDisagree(const <PredictionResult>[]), isFalse);
  });

  test(
    'selection follows the backend identifier and tolerates catalog changes',
    () {
      const models = [
        ModelOption(id: 'crnn_ctc_56', name: 'CRNN'),
        ModelOption(
          id: 'cnn_multihead_strong_aspect_40ep',
          name: 'CNN Multi-head ResNet18 (V4)',
          architecture: 'ResNet18',
        ),
      ];

      expect(
        findModelById(models, 'cnn_multihead_strong_aspect_40ep'),
        models[1],
      );
      expect(findModelById(models, 'model-added-later'), isNull);
      expect(findModelById(models, null), isNull);
    },
  );
}
