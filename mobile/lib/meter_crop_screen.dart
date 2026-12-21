import 'dart:typed_data';

import 'package:image/image.dart' as img;
import 'package:material_ui/material_ui.dart';

import 'hydro_theme.dart';

/// A lightweight, in-app cropper for the five-digit meter window.
///
/// Keeping crop interaction inside Flutter avoids a second Android activity
/// result round trip, which is where the current image_cropper plugin crashes
/// on the Galaxy A16 after returning from Samsung Camera.
class MeterCropScreen extends StatefulWidget {
  const MeterCropScreen({
    required this.imageBytes,
    required this.title,
    required this.instructions,
    required this.resetLabel,
    required this.cancelLabel,
    required this.applyLabel,
    required this.failedLabel,
    super.key,
  });

  final Uint8List imageBytes;
  final String title;
  final String instructions;
  final String resetLabel;
  final String cancelLabel;
  final String applyLabel;
  final String failedLabel;

  @override
  State<MeterCropScreen> createState() => _MeterCropScreenState();
}

class _MeterCropScreenState extends State<MeterCropScreen> {
  late final img.Image? _source = _decodeSource();
  late final Uint8List? _displayBytes = _makeDisplayBytes();
  // Start with the full source so an already-cropped validation image keeps
  // its native geometry until the user explicitly draws a smaller region.
  Rect _selection = const Rect.fromLTWH(0, 0, 1, 1);
  Offset? _dragStart;

  img.Image? _decodeSource() {
    final decoded = img.decodeImage(widget.imageBytes);
    return decoded == null ? null : img.bakeOrientation(decoded);
  }

  Uint8List? _makeDisplayBytes() {
    final source = _source;
    if (source == null) return null;
    return Uint8List.fromList(img.encodeJpg(source, quality: 92));
  }

  Offset _normalized(Offset point, Size size) => Offset(
    (point.dx / size.width).clamp(0.0, 1.0),
    (point.dy / size.height).clamp(0.0, 1.0),
  );

  void _startSelection(DragStartDetails details, Size size) {
    _dragStart = _normalized(details.localPosition, size);
    setState(() => _selection = Rect.fromPoints(_dragStart!, _dragStart!));
  }

  void _updateSelection(DragUpdateDetails details, Size size) {
    final start = _dragStart;
    if (start == null) return;
    setState(() {
      _selection = Rect.fromPoints(
        start,
        _normalized(details.localPosition, size),
      );
    });
  }

  void _applyCrop() {
    final source = _source;
    if (source == null) return;
    final left = (_selection.left * source.width)
        .floor()
        .clamp(0, source.width - 1)
        .toInt();
    final top = (_selection.top * source.height)
        .floor()
        .clamp(0, source.height - 1)
        .toInt();
    final right = (_selection.right * source.width)
        .ceil()
        .clamp(left + 1, source.width)
        .toInt();
    final bottom = (_selection.bottom * source.height)
        .ceil()
        .clamp(top + 1, source.height)
        .toInt();
    if (right - left < 8 || bottom - top < 8) return;

    final cropped = img.copyCrop(
      source,
      x: left,
      y: top,
      width: right - left,
      height: bottom - top,
    );
    Navigator.of(
      context,
    ).pop<Uint8List>(Uint8List.fromList(img.encodeJpg(cropped, quality: 94)));
  }

  @override
  Widget build(BuildContext context) {
    final source = _source;
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.title),
        leading: IconButton(
          tooltip: widget.cancelLabel,
          onPressed: () => Navigator.of(context).pop(),
          icon: const Icon(Icons.close),
        ),
      ),
      body: source == null
          ? Center(child: Text(widget.failedLabel))
          : SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
                child: Column(
                  children: [
                    Text(widget.instructions, textAlign: TextAlign.center),
                    const SizedBox(height: 12),
                    Expanded(
                      child: Center(
                        child: LayoutBuilder(
                          builder: (context, constraints) {
                            final fit = applyBoxFit(
                              BoxFit.contain,
                              Size(
                                source.width.toDouble(),
                                source.height.toDouble(),
                              ),
                              constraints.biggest,
                            );
                            final displaySize = fit.destination;
                            return SizedBox(
                              width: displaySize.width,
                              height: displaySize.height,
                              child: ClipRRect(
                                borderRadius: BorderRadius.circular(16),
                                child: LayoutBuilder(
                                  builder: (context, imageConstraints) {
                                    final size = imageConstraints.biggest;
                                    return GestureDetector(
                                      key: const ValueKey('meter-crop-image'),
                                      behavior: HitTestBehavior.opaque,
                                      onPanStart: (details) =>
                                          _startSelection(details, size),
                                      onPanUpdate: (details) =>
                                          _updateSelection(details, size),
                                      onPanEnd: (_) => _dragStart = null,
                                      child: Stack(
                                        fit: StackFit.expand,
                                        children: [
                                          Image.memory(
                                            _displayBytes!,
                                            fit: BoxFit.fill,
                                            gaplessPlayback: true,
                                          ),
                                          CustomPaint(
                                            painter: _CropSelectionPainter(
                                              selection: _selection,
                                            ),
                                          ),
                                        ],
                                      ),
                                    );
                                  },
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                    ),
                    Align(
                      alignment: Alignment.centerRight,
                      child: TextButton.icon(
                        onPressed: () => setState(
                          () => _selection = const Rect.fromLTWH(0, 0, 1, 1),
                        ),
                        icon: const Icon(Icons.refresh),
                        label: Text(widget.resetLabel),
                      ),
                    ),
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton(
                            onPressed: () => Navigator.of(context).pop(),
                            child: Text(widget.cancelLabel),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: FilledButton.icon(
                            onPressed: _applyCrop,
                            icon: const Icon(Icons.check),
                            label: Text(widget.applyLabel),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
    );
  }
}

class _CropSelectionPainter extends CustomPainter {
  const _CropSelectionPainter({required this.selection});

  final Rect selection;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Rect.fromLTRB(
      selection.left * size.width,
      selection.top * size.height,
      selection.right * size.width,
      selection.bottom * size.height,
    );
    final overlay = Path()
      ..addRect(Offset.zero & size)
      ..addRect(rect)
      ..fillType = PathFillType.evenOdd;
    canvas.drawPath(
      overlay,
      Paint()..color = HydroColors.deepNavy.withValues(alpha: .55),
    );
    canvas.drawRect(
      rect,
      Paint()
        ..color = HydroColors.coral
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.5,
    );
    const arm = 18.0;
    final cornerPaint = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 4
      ..strokeCap = StrokeCap.round;
    for (final corner in <Offset>[
      rect.topLeft,
      rect.topRight,
      rect.bottomLeft,
      rect.bottomRight,
    ]) {
      final dx = corner == rect.topLeft || corner == rect.bottomLeft
          ? arm
          : -arm;
      final dy = corner == rect.topLeft || corner == rect.topRight ? arm : -arm;
      canvas.drawLine(corner.translate(dx, 0), corner, cornerPaint);
      canvas.drawLine(corner.translate(0, dy), corner, cornerPaint);
    }
  }

  @override
  bool shouldRepaint(covariant _CropSelectionPainter oldDelegate) =>
      oldDelegate.selection != selection;
}
