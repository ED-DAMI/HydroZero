import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/rendering.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile/app_strings.dart';
import 'package:mobile/hydro_motion.dart';
import 'package:mobile/hydro_logo.dart';
import 'package:mobile/hydro_theme.dart';
import 'package:mobile/main.dart';
import 'package:mobile/models.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  tearDown(() => AppStrings.setLanguage('fr'));

  testWidgets('meter display keeps every actual digit and leading zeros', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: const Scaffold(body: HydroMeterDisplay(reading: '00029')),
      ),
    );

    expect(find.bySemanticsLabel('Reading 00029'), findsOneWidget);
    expect(find.text('0'), findsNWidgets(3));
    expect(find.text('2'), findsOneWidget);
    expect(find.text('9'), findsOneWidget);
    semantics.dispose();
  });

  testWidgets('transparent hero content remains usable with reduced motion', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: MediaQuery(
          data: const MediaQueryData(disableAnimations: true),
          child: const Scaffold(body: HydroWaveHero(child: Text('HydroZero'))),
        ),
      ),
    );

    expect(find.text('HydroZero'), findsOneWidget);
    expect(find.byType(HydroWaveHero), findsOneWidget);
    await tester.pump(const Duration(seconds: 1));
    expect(tester.takeException(), isNull);
  });

  testWidgets('scan frame line moves and returns through the image preview', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: const Scaffold(
          body: HydroScanningOverlay(
            scanning: true,
            child: SizedBox(width: 320, height: 240),
          ),
        ),
      ),
    );

    final painterFinder = find.descendant(
      of: find.byType(HydroScanningOverlay),
      matching: find.byType(CustomPaint),
    );
    final initial = tester.widget<CustomPaint>(painterFinder).painter!;
    await tester.pump(const Duration(seconds: 2));
    final bottom = tester.widget<CustomPaint>(painterFinder).painter!;
    expect(initial.shouldRepaint(bottom), isTrue);
    await tester.pump(const Duration(seconds: 2));
    final returned = tester.widget<CustomPaint>(painterFinder).painter!;
    expect(bottom.shouldRepaint(returned), isTrue);
    expect(tester.takeException(), isNull);
  });

  testWidgets('drop loader and liquid proportion expose their real labels', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: const Scaffold(
          body: Column(
            children: [
              HydroDropLoader(label: 'Recognizing image'),
              LiquidFillProgress(
                value: 0,
                label: 'Verified readings',
                valueLabel: '0 of 0',
              ),
              LiquidFillProgress(
                value: 1,
                label: 'Verified readings',
                valueLabel: '4 of 4',
              ),
            ],
          ),
        ),
      ),
    );

    expect(find.text('Recognizing image'), findsOneWidget);
    expect(find.text('0 of 0'), findsOneWidget);
    expect(find.text('4 of 4'), findsOneWidget);
    await tester.pump(const Duration(milliseconds: 250));
    expect(tester.takeException(), isNull);
  });

  testWidgets('internal brand mark is a static transparent blue droplet', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: const Scaffold(body: HydroWaterDropMark(size: 30)),
      ),
    );

    expect(find.bySemanticsLabel('HydroZero water drop'), findsOneWidget);
    expect(
      find.descendant(
        of: find.byType(HydroWaterDropMark),
        matching: find.byType(CustomPaint),
      ),
      findsOneWidget,
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('internal droplet mark has no motion controller', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: const Scaffold(body: HydroWaterDropMark(size: 30)),
      ),
    );
    final mark = find.byType(HydroWaterDropMark);
    final painter = tester
        .widget<CustomPaint>(
          find.descendant(of: mark, matching: find.byType(CustomPaint)),
        )
        .painter!;
    await tester.pump(const Duration(seconds: 2));
    final updated = tester
        .widget<CustomPaint>(
          find.descendant(of: mark, matching: find.byType(CustomPaint)),
        )
        .painter!;
    expect(painter.shouldRepaint(updated), isFalse);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Home slogan keeps both lines and coral wave compact', (
    tester,
  ) async {
    AppStrings.setLanguage('en');
    SharedPreferences.setMockInitialValues({
      'api_address': 'not-a-valid-api-address',
      'language_code': 'en',
    });
    await tester.pumpWidget(const MeterReviewApp());
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 1));

    expect(find.text('Every drop.'), findsOneWidget);
    expect(find.text('Every digit.'), findsOneWidget);
    expect(find.byType(HydroFlowSineWave), findsOneWidget);
    expect(find.byType(HydroWaterDropMark), findsAtLeastNWidgets(1));
    expect(find.byType(HydroScanningMark), findsNothing);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('History keeps the complete inference duration visible', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 780);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    AppStrings.setLanguage('en');
    final entry = HistoryEntry(
      id: 'duration-layout-regression',
      createdAt: DateTime(2026, 12, 24, 15, 39),
      thumbnail: '',
      prediction: const PredictionResult(
        text: '00029',
        confidence: null,
        durationMs: 732,
        model: ModelOption(id: 'crnn_ctc_56', name: 'CRNN CTC 56'),
      ),
      actualValue: '',
    );
    SharedPreferences.setMockInitialValues({
      'api_address': 'not-a-valid-api-address',
      'language_code': 'en',
      'reading_history': encodeHistory([entry]),
    });

    await tester.pumpWidget(const MeterReviewApp());
    await tester.pump(const Duration(seconds: 2));
    await tester.pump();
    await tester.tap(find.text('History').last);
    await tester.pump(const Duration(milliseconds: 300));

    final duration = find.text('732 ms');
    await tester.ensureVisible(duration);
    await tester.pump();
    expect(duration, findsOneWidget);
    expect(
      tester.renderObject<RenderParagraph>(duration).didExceedMaxLines,
      isFalse,
    );
    expect(tester.takeException(), isNull);

    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('brand splash reveals the wordmark and finishes', (tester) async {
    var finished = false;
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: HydroBrandSplash(onFinished: () => finished = true),
      ),
    );

    expect(find.text('HydroZero'), findsOneWidget);
    expect(find.text(AppStrings.slogan), findsOneWidget);
    await tester.pump(const Duration(milliseconds: 900));
    expect(find.byType(HydroWaterDropMark), findsOneWidget);
    await tester.pump(const Duration(milliseconds: 900));
    await tester.pump();
    expect(finished, isTrue);
    expect(tester.takeException(), isNull);
  });

  testWidgets('brand splash completes promptly with reduced motion', (
    tester,
  ) async {
    var finished = false;
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: MediaQuery(
          data: const MediaQueryData(disableAnimations: true),
          child: HydroBrandSplash(onFinished: () => finished = true),
        ),
      ),
    );
    await tester.pump();

    expect(finished, isTrue);
    expect(find.text('HydroZero'), findsOneWidget);
    expect(find.text(AppStrings.slogan), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  test('interface strings switch between French and English', () {
    AppStrings.setLanguage('en');
    expect(AppStrings.home, 'Home');
    expect(AppStrings.startScan, 'Start a scan');

    AppStrings.setLanguage('fr');
    expect(AppStrings.home, 'Accueil');
    expect(AppStrings.startScan, 'Commencer un scan');
  });
}
