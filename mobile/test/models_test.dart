import 'package:flutter_test/flutter_test.dart';
import 'package:mobile/models.dart';

void main() {
  test('history round trip preserves actual-value verification', () {
    final entry = HistoryEntry(
      id: 'attempt-1',
      createdAt: DateTime.utc(2026, 12, 17),
      thumbnail: 'jpeg-data',
      prediction: const PredictionResult(
        text: '00128',
        confidence: 0.9,
        durationMs: 120,
        model: ModelOption(id: 'reader-a', name: 'Lecteur A'),
      ),
      actualValue: '00123',
    );

    final restored = decodeHistory(encodeHistory([entry])).single;

    expect(restored.id, entry.id);
    expect(restored.thumbnail, entry.thumbnail);
    expect(restored.prediction.text, '00128');
    expect(restored.actualValue, '00123');
    expect(restored.isVerified, isTrue);
    expect(restored.isCorrect, isFalse);
  });
}
