import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;
import 'package:material_ui/material_ui.dart';
import 'package:mobile/meter_crop_screen.dart';

Uint8List _fixtureImage() {
  final image = img.Image(width: 200, height: 100);
  img.fill(image, color: img.ColorRgb8(20, 120, 143));
  return Uint8List.fromList(img.encodeJpg(image));
}

void main() {
  testWidgets(
    'default crop preserves source geometry and cancel returns none',
    (tester) async {
      final source = _fixtureImage();
      Uint8List? crop;
      var canceled = false;
      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) => Scaffold(
              body: Column(
                children: [
                  ElevatedButton(
                    onPressed: () async {
                      crop = await Navigator.of(context).push<Uint8List>(
                        MaterialPageRoute(
                          builder: (_) => MeterCropScreen(
                            imageBytes: source,
                            title: 'Crop digits',
                            instructions: 'Drag across the digits',
                            resetLabel: 'Reset',
                            cancelLabel: 'Cancel',
                            applyLabel: 'Use crop',
                            failedLabel: 'Invalid image',
                          ),
                        ),
                      );
                      canceled = crop == null;
                    },
                    child: const Text('Open crop'),
                  ),
                  Text('crop=${crop != null}; canceled=$canceled'),
                ],
              ),
            ),
          ),
        ),
      );

      await tester.tap(find.text('Open crop'));
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('meter-crop-image')), findsOneWidget);
      await tester.tap(find.text('Use crop'));
      await tester.pumpAndSettle();
      expect(crop, isNotNull);
      final decoded = img.decodeImage(crop!);
      expect(decoded, isNotNull);
      expect(decoded!.width, 200);
      expect(decoded.height, 100);

      await tester.tap(find.text('Open crop'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();
      expect(canceled, isTrue);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('manual crop drag changes the selected source area', (
    tester,
  ) async {
    Uint8List? crop;
    final source = _fixtureImage();
    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) => Scaffold(
            body: Center(
              child: ElevatedButton(
                onPressed: () async {
                  crop = await Navigator.of(context).push<Uint8List>(
                    MaterialPageRoute(
                      builder: (_) => MeterCropScreen(
                        imageBytes: source,
                        title: 'Crop digits',
                        instructions: 'Drag across the digits',
                        resetLabel: 'Reset',
                        cancelLabel: 'Cancel',
                        applyLabel: 'Use crop',
                        failedLabel: 'Invalid image',
                      ),
                    ),
                  );
                },
                child: const Text('Open crop'),
              ),
            ),
          ),
        ),
      ),
    );

    await tester.tap(find.text('Open crop'));
    await tester.pumpAndSettle();
    final imageRect = tester.getRect(
      find.byKey(const ValueKey('meter-crop-image')),
    );
    await tester.dragFrom(
      imageRect.topLeft + const Offset(20, 20),
      Offset(imageRect.width * .55, imageRect.height * .55),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Use crop'));
    await tester.pumpAndSettle();
    final decoded = img.decodeImage(crop!);
    expect(decoded, isNotNull);
    expect(decoded!.width, lessThan(120));
    expect(decoded.height, lessThan(65));
  });
}
