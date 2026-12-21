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
        expect(find.byType(NavigationBar), findsOneWidget);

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
}
