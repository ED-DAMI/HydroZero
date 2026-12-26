import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile/app_strings.dart';
import 'package:mobile/main.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  for (final language in ['fr', 'en']) {
    testWidgets(
      'app root provides Material localizations and navigation in $language',
      (tester) async {
        AppStrings.setLanguage('fr');
        SharedPreferences.setMockInitialValues({
          'api_address': 'not-a-valid-api-address',
          'language_code': language,
        });

        await tester.pumpWidget(const MeterReviewApp());
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 1));

        final appBar = find.byType(AppBar);
        expect(appBar, findsOneWidget);
        for (final label
            in language == 'fr'
                ? const ['Accueil', 'Scanner', 'Historique', 'Arène']
                : const ['Home', 'Scan', 'History', 'Arena']) {
          expect(find.text(label), findsWidgets);
        }

        final appBarContext = tester.element(appBar);
        expect(Localizations.localeOf(appBarContext).languageCode, language);
        expect(
          Localizations.of<MaterialLocalizations>(
            appBarContext,
            MaterialLocalizations,
          ),
          isNotNull,
        );
        expect(
          find.text(language == 'fr' ? 'Accueil' : 'Home'),
          findsOneWidget,
        );
        expect(tester.takeException(), isNull);

        await tester.pumpWidget(const SizedBox.shrink());
      },
    );
  }

  testWidgets(
    'Crystal Water navigation opens all four screens on a narrow phone',
    (tester) async {
      tester.view.physicalSize = const Size(360, 780);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      AppStrings.setLanguage('en');
      SharedPreferences.setMockInitialValues({
        'api_address': 'not-a-valid-api-address',
        'language_code': 'en',
      });

      await tester.pumpWidget(const MeterReviewApp());
      await tester.pump(const Duration(seconds: 2));
      await tester.pump();
      expect(find.byKey(const ValueKey('home-page')), findsOneWidget);
      expect(tester.takeException(), isNull);

      for (final step in const [
        ('Scan', 'scan-page'),
        ('History', 'history-page'),
        ('Arena', 'arena-page'),
        ('Home', 'home-page'),
      ]) {
        await tester.tap(find.text(step.$1).last);
        await tester.pump(const Duration(milliseconds: 300));
        expect(find.byKey(ValueKey(step.$2)), findsOneWidget);
        final exception = tester.takeException();
        expect(exception, isNull, reason: step.$1);
      }

      await tester.pumpWidget(const SizedBox.shrink());
    },
  );
}
