import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile/app_strings.dart';
import 'package:mobile/hydro_motion.dart';
import 'package:mobile/hydro_logo.dart';
import 'package:mobile/hydro_theme.dart';
import 'package:mobile/main.dart';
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

  testWidgets('scanner mark renders the HydroZero identity without text', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: const Scaffold(body: HydroScanMark(size: 112)),
      ),
    );

    expect(find.bySemanticsLabel('HydroZero scanner logo'), findsOneWidget);
    expect(
      find.descendant(
        of: find.byType(HydroScanMark),
        matching: find.byType(CustomPaint),
      ),
      findsNWidgets(2),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('header scan line moves while the static logo stays isolated', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: HydroTheme.light(),
        home: const Scaffold(body: HydroScanningMark(size: 40)),
      ),
    );

    final logo = find.byType(HydroScanMark);
    final paints = find.descendant(
      of: logo,
      matching: find.byType(CustomPaint),
    );
    expect(paints, findsNWidgets(2));
    final initialStatic = tester.widgetList<CustomPaint>(paints).first.painter!;
    final initialLine = tester.widgetList<CustomPaint>(paints).last.painter!;

    await tester.pump(const Duration(seconds: 2));
    final updated = tester.widgetList<CustomPaint>(paints).toList();
    expect(initialStatic.shouldRepaint(updated.first.painter!), isFalse);
    expect(initialLine.shouldRepaint(updated.last.painter!), isTrue);
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'header scan line and slogan wave stay still with reduced motion',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: HydroTheme.light(),
          home: MediaQuery(
            data: const MediaQueryData(disableAnimations: true),
            child: const Scaffold(
              body: Column(
                children: [HydroScanningMark(size: 40), HydroFlowSineWave()],
              ),
            ),
          ),
        ),
      );

      final logoPaints = find.descendant(
        of: find.byType(HydroScanMark),
        matching: find.byType(CustomPaint),
      );
      final linePainter = tester
          .widgetList<CustomPaint>(logoPaints)
          .last
          .painter!;
      final wavePainter = tester
          .widgetList<CustomPaint>(
            find.descendant(
              of: find.byType(HydroFlowSineWave),
              matching: find.byType(CustomPaint),
            ),
          )
          .single
          .painter!;

      await tester.pump(const Duration(seconds: 2));
      final updatedLogo = tester
          .widgetList<CustomPaint>(logoPaints)
          .last
          .painter!;
      final updatedWave = tester
          .widgetList<CustomPaint>(
            find.descendant(
              of: find.byType(HydroFlowSineWave),
              matching: find.byType(CustomPaint),
            ),
          )
          .single
          .painter!;
      expect(linePainter.shouldRepaint(updatedLogo), isFalse);
      expect(wavePainter.shouldRepaint(updatedWave), isFalse);
      expect(tester.takeException(), isNull);
    },
  );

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
    expect(find.byType(HydroScanningMark), findsOneWidget);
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
    expect(find.byType(HydroScanMark), findsNothing);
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
