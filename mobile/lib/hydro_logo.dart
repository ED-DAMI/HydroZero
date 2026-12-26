import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import 'app_strings.dart';
import 'hydro_theme.dart';

/// Minimal internal HydroZero mark: a blue outlined droplet on transparency.
class HydroWaterDropMark extends StatelessWidget {
  const HydroWaterDropMark({
    this.size = 30,
    this.semanticsLabel = 'HydroZero water drop',
    super.key,
  });

  final double size;
  final String? semanticsLabel;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      image: true,
      label: semanticsLabel,
      child: ExcludeSemantics(
        child: RepaintBoundary(
          child: SizedBox.square(
            dimension: size,
            child: const CustomPaint(painter: _HydroWaterDropPainter()),
          ),
        ),
      ),
    );
  }
}

class _HydroWaterDropPainter extends CustomPainter {
  const _HydroWaterDropPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final unit = math.min(size.width, size.height);
    final centerX = size.width / 2;
    final drop = Path()
      ..moveTo(centerX, size.height * .08)
      ..cubicTo(
        centerX - unit * .15,
        size.height * .31,
        centerX - unit * .39,
        size.height * .48,
        centerX - unit * .39,
        size.height * .65,
      )
      ..cubicTo(
        centerX - unit * .39,
        size.height * .82,
        centerX - unit * .22,
        size.height * .92,
        centerX,
        size.height * .92,
      )
      ..cubicTo(
        centerX + unit * .22,
        size.height * .92,
        centerX + unit * .39,
        size.height * .82,
        centerX + unit * .39,
        size.height * .65,
      )
      ..cubicTo(
        centerX + unit * .39,
        size.height * .48,
        centerX + unit * .15,
        size.height * .31,
        centerX,
        size.height * .08,
      );
    canvas.drawPath(
      drop,
      Paint()
        ..color = HydroColors.primaryBlue
        ..style = PaintingStyle.stroke
        ..strokeWidth = unit * .075
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );

    final wave = Path()
      ..moveTo(size.width * .12, size.height * .88)
      ..cubicTo(
        size.width * .25,
        size.height * .78,
        size.width * .35,
        size.height * .78,
        size.width * .5,
        size.height * .88,
      )
      ..cubicTo(
        size.width * .65,
        size.height * .98,
        size.width * .75,
        size.height * .98,
        size.width * .88,
        size.height * .88,
      );
    canvas.drawPath(
      wave,
      Paint()
        ..color = HydroColors.cyanHighlight
        ..style = PaintingStyle.stroke
        ..strokeWidth = unit * .055
        ..strokeCap = StrokeCap.round,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// HydroZero's scanner-and-droplet mark. The mark contains no text.
class HydroScanMark extends StatelessWidget {
  const HydroScanMark({
    this.size = 40,
    this.scanPosition = 0.5,
    this.semanticsLabel = 'HydroZero scanner logo',
    super.key,
  });

  final double size;
  final double scanPosition;
  final String? semanticsLabel;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      image: true,
      label: semanticsLabel,
      child: ExcludeSemantics(
        child: RepaintBoundary(
          child: SizedBox.square(
            dimension: size,
            child: Stack(
              fit: StackFit.expand,
              children: [
                const CustomPaint(painter: _HydroStaticPainter()),
                CustomPaint(
                  painter: _HydroScanLinePainter(scanPosition: scanPosition),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _HydroStaticPainter extends CustomPainter {
  const _HydroStaticPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final unit = math.min(size.width, size.height);
    final left = (size.width - unit) / 2;
    final top = (size.height - unit) / 2;
    final rect = Rect.fromLTWH(left, top, unit, unit);
    canvas.drawRRect(
      RRect.fromRectAndRadius(rect, Radius.circular(unit * 0.235)),
      Paint()..color = HydroColors.deepNavy,
    );

    final bracketPaint = Paint()
      ..color = HydroColors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = unit * 0.055
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    final bracketPath = Path()
      ..moveTo(left + unit * 0.36, top + unit * 0.27)
      ..lineTo(left + unit * 0.29, top + unit * 0.27)
      ..quadraticBezierTo(
        left + unit * 0.245,
        top + unit * 0.27,
        left + unit * 0.245,
        top + unit * 0.315,
      )
      ..lineTo(left + unit * 0.245, top + unit * 0.39)
      ..moveTo(left + unit * 0.64, top + unit * 0.27)
      ..lineTo(left + unit * 0.71, top + unit * 0.27)
      ..quadraticBezierTo(
        left + unit * 0.755,
        top + unit * 0.27,
        left + unit * 0.755,
        top + unit * 0.315,
      )
      ..lineTo(left + unit * 0.755, top + unit * 0.39)
      ..moveTo(left + unit * 0.245, top + unit * 0.61)
      ..lineTo(left + unit * 0.245, top + unit * 0.685)
      ..quadraticBezierTo(
        left + unit * 0.245,
        top + unit * 0.73,
        left + unit * 0.29,
        top + unit * 0.73,
      )
      ..lineTo(left + unit * 0.36, top + unit * 0.73)
      ..moveTo(left + unit * 0.755, top + unit * 0.61)
      ..lineTo(left + unit * 0.755, top + unit * 0.685)
      ..quadraticBezierTo(
        left + unit * 0.755,
        top + unit * 0.73,
        left + unit * 0.71,
        top + unit * 0.73,
      )
      ..lineTo(left + unit * 0.64, top + unit * 0.73);
    canvas.drawPath(bracketPath, bracketPaint);

    final drop = Path()
      ..moveTo(left + unit * 0.5, top + unit * 0.335)
      ..cubicTo(
        left + unit * 0.455,
        top + unit * 0.405,
        left + unit * 0.395,
        top + unit * 0.47,
        left + unit * 0.395,
        top + unit * 0.535,
      )
      ..cubicTo(
        left + unit * 0.395,
        top + unit * 0.605,
        left + unit * 0.44,
        top + unit * 0.655,
        left + unit * 0.5,
        top + unit * 0.655,
      )
      ..cubicTo(
        left + unit * 0.56,
        top + unit * 0.655,
        left + unit * 0.605,
        top + unit * 0.605,
        left + unit * 0.605,
        top + unit * 0.535,
      )
      ..cubicTo(
        left + unit * 0.605,
        top + unit * 0.47,
        left + unit * 0.545,
        top + unit * 0.405,
        left + unit * 0.5,
        top + unit * 0.335,
      )
      ..close();
    canvas.drawPath(drop, Paint()..color = HydroColors.mintTeal);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _HydroScanLinePainter extends CustomPainter {
  const _HydroScanLinePainter({required this.scanPosition});

  final double scanPosition;

  @override
  void paint(Canvas canvas, Size size) {
    final unit = math.min(size.width, size.height);
    final left = (size.width - unit) / 2;
    final top = (size.height - unit) / 2;
    final frame = Rect.fromLTWH(
      left + unit * 0.23,
      top + unit * 0.23,
      unit * 0.54,
      unit * 0.54,
    );
    canvas.save();
    canvas.clipRRect(
      RRect.fromRectAndRadius(frame, Radius.circular(unit * 0.045)),
    );

    final y = top + unit * scanPosition.clamp(0.31, 0.69);
    final start = left + unit * 0.32;
    final end = left + unit * 0.68;
    canvas.drawLine(
      Offset(start, y),
      Offset(end, y),
      Paint()
        ..color = HydroColors.coral.withValues(alpha: 0.22)
        ..strokeWidth = unit * 0.09
        ..strokeCap = StrokeCap.round
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 2.2),
    );
    canvas.drawLine(
      Offset(start, y),
      Offset(end, y),
      Paint()
        ..color = HydroColors.coral
        ..strokeWidth = unit * 0.035
        ..strokeCap = StrokeCap.round,
    );
    canvas.restore();
  }

  @override
  bool shouldRepaint(_HydroScanLinePainter oldDelegate) =>
      oldDelegate.scanPosition != scanPosition;
}

/// Brief in-app splash shown while local preferences and the model catalog
/// initialize. The scanner animation is decorative, not model inference.
class HydroBrandSplash extends StatefulWidget {
  const HydroBrandSplash({required this.onFinished, super.key});

  final VoidCallback onFinished;

  @override
  State<HydroBrandSplash> createState() => _HydroBrandSplashState();
}

class _HydroBrandSplashState extends State<HydroBrandSplash>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1700),
  );
  bool _reducedMotion = false;
  bool _appActive = true;
  bool _finished = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _appActive =
        WidgetsBinding.instance.lifecycleState == null ||
        WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;
    _controller.addStatusListener(_handleStatus);
    _controller.forward();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reducedMotion = MediaQuery.disableAnimationsOf(context);
    if (_reducedMotion) {
      _controller.value = 1;
      _finish();
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _appActive = state == AppLifecycleState.resumed;
    if (_reducedMotion) return;
    if (!_appActive) {
      _controller.stop(canceled: false);
    } else if (!_finished) {
      _controller.forward();
    }
  }

  void _handleStatus(AnimationStatus status) {
    if (status == AnimationStatus.completed) _finish();
  }

  void _finish() {
    if (_finished || !mounted) return;
    _finished = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) widget.onFinished();
    });
  }

  double _interval(double value, double start, double end) =>
      Curves.easeOut.transform(((value - start) / (end - start)).clamp(0, 1));

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Material(
      color: HydroColors.softAqua,
      child: Stack(
        fit: StackFit.expand,
        children: [
          const Positioned.fill(
            child: CustomPaint(painter: _SplashWavesPainter()),
          ),
          SafeArea(
            child: Center(
              child: AnimatedBuilder(
                animation: _controller,
                builder: (context, _) {
                  final value = _controller.value;
                  final brand = _reducedMotion
                      ? 1.0
                      : _interval(value, 0.43, 0.68);
                  final slogan = _reducedMotion
                      ? 1.0
                      : _interval(value, 0.57, 0.8);
                  return Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const SizedBox(height: 10),
                      Opacity(
                        opacity: brand,
                        child: Transform.translate(
                          offset: Offset(0, 9 * (1 - brand)),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const HydroWaterDropMark(size: 34),
                              const SizedBox(width: 9),
                              Text(
                                AppStrings.appTitle,
                                style: Theme.of(context)
                                    .textTheme
                                    .headlineMedium
                                    ?.copyWith(
                                      fontSize: 32,
                                      letterSpacing: -0.8,
                                    ),
                              ),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(height: 5),
                      Opacity(
                        opacity: slogan,
                        child: Text(
                          AppStrings.slogan,
                          style: Theme.of(context).textTheme.bodyMedium
                              ?.copyWith(
                                color: HydroColors.oceanTeal,
                                fontSize: 14,
                                fontWeight: FontWeight.w600,
                              ),
                        ),
                      ),
                    ],
                  );
                },
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _SplashWavesPainter extends CustomPainter {
  const _SplashWavesPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final waves = <(Color, double, double)>[
      (HydroColors.aquaBlue.withValues(alpha: 0.34), 0.84, 0.035),
      (HydroColors.oceanTeal.withValues(alpha: 0.27), 0.91, 0.03),
    ];
    for (final (color, baseline, amplitude) in waves) {
      final path = Path()..moveTo(0, size.height * baseline);
      for (double x = 0; x <= size.width; x += 5) {
        final y =
            size.height * baseline +
            math.sin((x / size.width) * math.pi * 2 + 0.8) *
                size.height *
                amplitude;
        path.lineTo(x, y);
      }
      path
        ..lineTo(size.width, size.height)
        ..lineTo(0, size.height)
        ..close();
      canvas.drawPath(path, Paint()..color = color);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
