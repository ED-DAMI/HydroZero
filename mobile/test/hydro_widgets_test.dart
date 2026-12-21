import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile/app_strings.dart';
import 'package:mobile/hydro_motion.dart';
import 'package:mobile/hydro_logo.dart';
import 'package:mobile/hydro_theme.dart';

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

  testWidgets('wave hero has a static reduced-motion presentation', (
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
    expect(find.byType(CustomPaint), findsWidgets);
    await tester.pump(const Duration(seconds: 1));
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
      findsOneWidget,
    );
    expect(tester.takeException(), isNull);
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
    expect(find.byType(HydroScanMark), findsOneWidget);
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
