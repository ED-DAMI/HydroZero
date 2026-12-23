import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile/home_activity.dart';
import 'package:mobile/models.dart';

HistoryEntry _entry({required DateTime date, String actualValue = ''}) =>
    HistoryEntry(
      id: date.toIso8601String() + actualValue,
      createdAt: date,
      thumbnail: '',
      prediction: const PredictionResult(
        text: '00029',
        confidence: null,
        durationMs: null,
        model: ModelOption(id: 'test-model', name: 'Test model'),
      ),
      actualValue: actualValue,
    );

void main() {
  final endDate = DateTime(2026, 12, 23, 12);

  testWidgets('activity sparkline paints real counts and the empty state', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: SizedBox(
          width: 160,
          height: 40,
          child: HydroActivitySparkline(values: [0, 1, 3, 2, 4, 3, 5]),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);

    await tester.pumpWidget(
      const MaterialApp(
        home: SizedBox(
          width: 160,
          height: 40,
          child: HydroActivitySparkline(values: [0, 0, 0, 0, 0, 0, 0]),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });

  test('weekly chart counts actual saved results by local calendar day', () {
    final entries = [
      _entry(date: DateTime(2026, 12, 17, 9)),
      _entry(date: DateTime(2026, 12, 17, 10), actualValue: '00029'),
      _entry(date: DateTime(2026, 12, 19, 11)),
      _entry(date: DateTime(2026, 12, 21, 8), actualValue: '00030'),
      _entry(date: DateTime(2026, 12, 23, 7)),
      _entry(date: DateTime(2026, 12, 16, 20)), // Outside the seven-day window.
      _entry(date: DateTime(2026, 12, 24, 8)), // Future entries are excluded.
    ];

    expect(weeklyReadingActivity(entries, through: endDate), [
      2,
      0,
      1,
      0,
      1,
      0,
      1,
    ]);
  });

  test('reviewed chart includes only human-confirmed local results', () {
    final entries = [
      _entry(date: DateTime(2026, 12, 17, 9)),
      _entry(date: DateTime(2026, 12, 17, 10), actualValue: '00029'),
      _entry(date: DateTime(2026, 12, 21, 8), actualValue: '00030'),
      _entry(date: DateTime(2026, 12, 23, 7)),
    ];

    expect(
      weeklyReadingActivity(entries, through: endDate, verifiedOnly: true),
      [1, 0, 0, 0, 1, 0, 0],
    );
  });

  test('empty history yields seven honest zero-value days', () {
    expect(weeklyReadingActivity([], through: endDate), List.filled(7, 0));
  });
}
