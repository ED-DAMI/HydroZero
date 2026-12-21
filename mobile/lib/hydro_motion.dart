import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import 'hydro_theme.dart';
import 'hydro_logo.dart';

class HydroWaveHero extends StatefulWidget {
  const HydroWaveHero({required this.child, this.height = 210, super.key});

  final Widget child;
  final double height;

  @override
  State<HydroWaveHero> createState() => _HydroWaveHeroState();
}

class _HydroWaveHeroState extends State<HydroWaveHero>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 12),
  )..repeat();
  bool _reducedMotion = false;
  bool _appActive = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _appActive =
        WidgetsBinding.instance.lifecycleState == null ||
        WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reducedMotion = MediaQuery.disableAnimationsOf(context);
    _syncAnimation();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _appActive = state == AppLifecycleState.resumed;
    _syncAnimation();
  }

  void _syncAnimation() {
    if (!mounted) return;
    if (_reducedMotion ||
        !_appActive ||
        !TickerMode.valuesOf(context).enabled) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(28),
      child: SizedBox(
        height: widget.height,
        child: Stack(
          fit: StackFit.expand,
          children: [
            const DecoratedBox(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [HydroColors.deepNavy, HydroColors.oceanTeal],
                ),
              ),
            ),
            AnimatedBuilder(
              animation: _controller,
              builder: (context, _) => CustomPaint(
                painter: _WavePainter(
                  phase: _reducedMotion ? 0 : _controller.value * math.pi * 2,
                ),
              ),
            ),
            Positioned.fill(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Align(alignment: Alignment.topLeft, child: widget.child),
              ),
            ),
            if (_reducedMotion)
              const Positioned.fill(
                child: IgnorePointer(
                  child: CustomPaint(painter: _StaticWaterAccentPainter()),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _WavePainter extends CustomPainter {
  const _WavePainter({required this.phase});

  final double phase;

  @override
  void paint(Canvas canvas, Size size) {
    final layers = <(Color, double, double, double)>[
      (HydroColors.mintTeal.withValues(alpha: 0.24), 0.76, 10, -0.4),
      (HydroColors.aquaBlue.withValues(alpha: 0.52), 0.86, 8, 1.2),
      (HydroColors.oceanTeal.withValues(alpha: 0.78), 0.96, 6, 2.3),
    ];
    for (final (color, level, amplitude, offset) in layers) {
      final path = Path()..moveTo(0, size.height * level);
      for (double x = 0; x <= size.width; x += 5) {
        final progress = x / size.width;
        final y =
            size.height * level +
            math.sin(progress * math.pi * 2 + phase + offset) * amplitude;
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
  bool shouldRepaint(_WavePainter oldDelegate) => oldDelegate.phase != phase;
}

/// A compact, horizontally flowing coral accent used under the Home slogan.
/// The text around it stays still; only this clipped canvas is animated.
class HydroFlowSineWave extends StatefulWidget {
  const HydroFlowSineWave({this.width = 176, this.height = 24, super.key});

  final double width;
  final double height;

  @override
  State<HydroFlowSineWave> createState() => _HydroFlowSineWaveState();
}

class _HydroFlowSineWaveState extends State<HydroFlowSineWave>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 5),
  );
  bool _reducedMotion = false;
  bool _appActive = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _appActive =
        WidgetsBinding.instance.lifecycleState == null ||
        WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reducedMotion = MediaQuery.disableAnimationsOf(context);
    _syncAnimation();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _appActive = state == AppLifecycleState.resumed;
    _syncAnimation();
  }

  void _syncAnimation() {
    if (!mounted) return;
    if (_reducedMotion ||
        !_appActive ||
        !TickerMode.valuesOf(context).enabled) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ExcludeSemantics(
      child: RepaintBoundary(
        child: SizedBox(
          width: widget.width,
          height: widget.height,
          child: AnimatedBuilder(
            animation: _controller,
            builder: (context, _) => CustomPaint(
              painter: _HydroFlowSinePainter(
                phase: _reducedMotion ? 0 : _controller.value * math.pi * 2,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _HydroFlowSinePainter extends CustomPainter {
  const _HydroFlowSinePainter({required this.phase});

  final double phase;

  @override
  void paint(Canvas canvas, Size size) {
    if (size.isEmpty) return;
    final midY = size.height * 0.52;
    const cycles = 2.35;
    final path = Path();
    for (double x = 0; x <= size.width; x += 1.5) {
      final y =
          midY +
          math.sin(x / size.width * math.pi * 2 * cycles + phase) *
              size.height *
              0.28;
      if (x == 0) {
        path.moveTo(x, y);
      } else {
        path.lineTo(x, y);
      }
    }
    canvas.drawPath(
      path,
      Paint()
        ..color = HydroColors.coral
        ..style = PaintingStyle.stroke
        ..strokeWidth = 3.2
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
  }

  @override
  bool shouldRepaint(_HydroFlowSinePainter oldDelegate) =>
      oldDelegate.phase != phase;
}

/// The scanner logo with a live line, used on the scan workspace only.
/// It is decorative until an API request starts; request state is shown by
/// [HydroDropLoader] and the image preview overlay.
class HydroScanningMark extends StatefulWidget {
  const HydroScanningMark({this.size = 72, super.key});

  final double size;

  @override
  State<HydroScanningMark> createState() => _HydroScanningMarkState();
}

class _HydroScanningMarkState extends State<HydroScanningMark>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 4),
  );
  bool _reducedMotion = false;
  bool _appActive = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _appActive =
        WidgetsBinding.instance.lifecycleState == null ||
        WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reducedMotion = MediaQuery.disableAnimationsOf(context);
    _syncAnimation();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _appActive = state == AppLifecycleState.resumed;
    _syncAnimation();
  }

  void _syncAnimation() {
    if (!mounted) return;
    if (_reducedMotion ||
        !_appActive ||
        !TickerMode.valuesOf(context).enabled) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _controller,
      builder: (context, _) {
        final position = _reducedMotion
            ? 0.5
            : 0.31 +
                  0.38 *
                      (0.5 - 0.5 * math.cos(_controller.value * math.pi * 2));
        return HydroScanMark(size: widget.size, scanPosition: position);
      },
    );
  }
}

/// Adds the logo's bracket-and-scan-line treatment to a real image preview.
/// The line moves only while the caller reports an active API request.
class HydroScanningOverlay extends StatefulWidget {
  const HydroScanningOverlay({
    required this.child,
    required this.scanning,
    this.borderRadius = const BorderRadius.all(Radius.circular(18)),
    super.key,
  });

  final Widget child;
  final bool scanning;
  final BorderRadius borderRadius;

  @override
  State<HydroScanningOverlay> createState() => _HydroScanningOverlayState();
}

class _HydroScanningOverlayState extends State<HydroScanningOverlay>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1400),
  );
  bool _reducedMotion = false;
  bool _appActive = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _appActive =
        WidgetsBinding.instance.lifecycleState == null ||
        WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;
  }

  @override
  void didUpdateWidget(covariant HydroScanningOverlay oldWidget) {
    super.didUpdateWidget(oldWidget);
    _syncAnimation();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reducedMotion = MediaQuery.disableAnimationsOf(context);
    _syncAnimation();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _appActive = state == AppLifecycleState.resumed;
    _syncAnimation();
  }

  void _syncAnimation() {
    if (!mounted) return;
    if (!widget.scanning ||
        _reducedMotion ||
        !_appActive ||
        !TickerMode.valuesOf(context).enabled) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: widget.borderRadius,
      child: Stack(
        fit: StackFit.expand,
        children: [
          widget.child,
          IgnorePointer(
            child: AnimatedBuilder(
              animation: _controller,
              builder: (context, _) => CustomPaint(
                painter: _ScanningFramePainter(
                  progress: widget.scanning && !_reducedMotion
                      ? _controller.value
                      : 0.5,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _ScanningFramePainter extends CustomPainter {
  const _ScanningFramePainter({required this.progress});

  final double progress;

  @override
  void paint(Canvas canvas, Size size) {
    const inset = 12.0;
    final bracketWidth = math.min(26.0, size.width * 0.12);
    final bracketHeight = math.min(22.0, size.height * 0.23);
    final rect = Rect.fromLTWH(
      inset,
      inset,
      math.max(0, size.width - inset * 2),
      math.max(0, size.height - inset * 2),
    );
    final bracketPaint = Paint()
      ..color = HydroColors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3
      ..strokeCap = StrokeCap.round
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 1.2);
    for (final (corner, dx, dy) in <(Offset, double, double)>[
      (rect.topLeft, 1, 1),
      (rect.topRight, -1, 1),
      (rect.bottomLeft, 1, -1),
      (rect.bottomRight, -1, -1),
    ]) {
      canvas.drawLine(
        corner,
        corner.translate(bracketWidth * dx, 0),
        bracketPaint,
      );
      canvas.drawLine(
        corner,
        corner.translate(0, bracketHeight * dy),
        bracketPaint,
      );
    }
    final y = inset + (rect.height - inset * 2) * progress;
    canvas.drawLine(
      Offset(inset + 8, y),
      Offset(size.width - inset - 8, y),
      Paint()
        ..color = HydroColors.coral.withValues(alpha: 0.3)
        ..strokeWidth = 8
        ..strokeCap = StrokeCap.round
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 5),
    );
    canvas.drawLine(
      Offset(inset + 8, y),
      Offset(size.width - inset - 8, y),
      Paint()
        ..color = HydroColors.coral
        ..strokeWidth = 3
        ..strokeCap = StrokeCap.round,
    );
  }

  @override
  bool shouldRepaint(_ScanningFramePainter oldDelegate) =>
      oldDelegate.progress != progress;
}

class _StaticWaterAccentPainter extends CustomPainter {
  const _StaticWaterAccentPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = HydroColors.aquaBlue.withValues(alpha: 0.13)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5;
    canvas.drawArc(
      Rect.fromCircle(center: Offset(size.width - 12, 14), radius: 26),
      0.4,
      math.pi * 1.2,
      false,
      paint,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class HydroDropLoader extends StatefulWidget {
  const HydroDropLoader({required this.label, super.key});

  final String label;

  @override
  State<HydroDropLoader> createState() => _HydroDropLoaderState();
}

class _HydroDropLoaderState extends State<HydroDropLoader>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1500),
  )..repeat();
  bool _reducedMotion = false;
  bool _appActive = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _appActive =
        WidgetsBinding.instance.lifecycleState == null ||
        WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reducedMotion = MediaQuery.disableAnimationsOf(context);
    _syncAnimation();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _appActive = state == AppLifecycleState.resumed;
    _syncAnimation();
  }

  void _syncAnimation() {
    if (!mounted) return;
    if (_reducedMotion ||
        !_appActive ||
        !TickerMode.valuesOf(context).enabled) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Semantics(
      liveRegion: true,
      label: widget.label,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
          child: Row(
            children: [
              SizedBox(
                width: 46,
                height: 62,
                child: AnimatedBuilder(
                  animation: _controller,
                  builder: (context, _) => CustomPaint(
                    painter: _DropPainter(
                      progress: _reducedMotion ? 0.48 : _controller.value,
                      reduceMotion: _reducedMotion,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  widget.label,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _DropPainter extends CustomPainter {
  const _DropPainter({required this.progress, required this.reduceMotion});

  final double progress;
  final bool reduceMotion;

  @override
  void paint(Canvas canvas, Size size) {
    final centerX = size.width / 2;
    final impactY = size.height * 0.68;
    final dropPaint = Paint()..color = HydroColors.oceanTeal;
    if (reduceMotion) {
      _drawDrop(canvas, Offset(centerX, impactY - 15), 8, dropPaint);
      _drawRipple(canvas, centerX, impactY, 18, 0.55);
      return;
    }

    const fallEnd = 0.52;
    if (progress < fallEnd) {
      final t = Curves.easeIn.transform(progress / fallEnd);
      final y = -8 + (impactY - 8) * t;
      _drawDrop(canvas, Offset(centerX, y), 7, dropPaint);
    } else {
      final t = (progress - fallEnd) / (1 - fallEnd);
      _drawRipple(canvas, centerX, impactY, 4 + t * 18, 0.6 * (1 - t));
      _drawRipple(
        canvas,
        centerX,
        impactY,
        3 + ((t + 0.35) % 1) * 21,
        0.34 * (1 - t),
      );
    }
  }

  void _drawDrop(Canvas canvas, Offset center, double radius, Paint paint) {
    final path = Path()
      ..moveTo(center.dx, center.dy - radius * 1.55)
      ..quadraticBezierTo(
        center.dx - radius * 0.2,
        center.dy - radius * 0.45,
        center.dx - radius * 0.72,
        center.dy + radius * 0.25,
      )
      ..arcToPoint(
        Offset(center.dx + radius * 0.72, center.dy + radius * 0.25),
        radius: Radius.circular(radius),
        clockwise: false,
      )
      ..quadraticBezierTo(
        center.dx + radius * 0.2,
        center.dy - radius * 0.45,
        center.dx,
        center.dy - radius * 1.55,
      )
      ..close();
    canvas.drawPath(path, paint);
  }

  void _drawRipple(
    Canvas canvas,
    double x,
    double y,
    double radius,
    double alpha,
  ) {
    final paint = Paint()
      ..color = HydroColors.aquaBlue.withValues(alpha: alpha)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2;
    canvas.drawOval(
      Rect.fromCenter(
        center: Offset(x, y),
        width: radius * 2.15,
        height: math.max(3, radius * 0.45),
      ),
      paint,
    );
  }

  @override
  bool shouldRepaint(_DropPainter oldDelegate) =>
      oldDelegate.progress != progress ||
      oldDelegate.reduceMotion != reduceMotion;
}

class LiquidFillProgress extends StatefulWidget {
  const LiquidFillProgress({
    required this.value,
    required this.label,
    required this.valueLabel,
    super.key,
  }) : assert(value >= 0 && value <= 1);

  final double value;
  final String label;
  final String valueLabel;

  @override
  State<LiquidFillProgress> createState() => _LiquidFillProgressState();
}

class _LiquidFillProgressState extends State<LiquidFillProgress>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 9),
  )..repeat();
  bool _reducedMotion = false;
  bool _appActive = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _appActive =
        WidgetsBinding.instance.lifecycleState == null ||
        WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reducedMotion = MediaQuery.disableAnimationsOf(context);
    _syncAnimation();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _appActive = state == AppLifecycleState.resumed;
    _syncAnimation();
  }

  void _syncAnimation() {
    if (!mounted) return;
    if (_reducedMotion ||
        !_appActive ||
        !TickerMode.valuesOf(context).enabled) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: widget.label,
      value: widget.valueLabel,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: SizedBox(
          height: 58,
          child: Stack(
            children: [
              const Positioned.fill(
                child: ColoredBox(color: HydroColors.softAqua),
              ),
              Positioned.fill(
                child: AnimatedBuilder(
                  animation: _controller,
                  builder: (context, _) => CustomPaint(
                    painter: _LiquidPainter(
                      value: widget.value,
                      phase: _reducedMotion
                          ? 0
                          : _controller.value * math.pi * 2,
                    ),
                  ),
                ),
              ),
              Center(
                child: Text(
                  widget.valueLabel,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    color: HydroColors.deepNavy,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _LiquidPainter extends CustomPainter {
  const _LiquidPainter({required this.value, required this.phase});

  final double value;
  final double phase;

  @override
  void paint(Canvas canvas, Size size) {
    if (value <= 0) return;
    final fillWidth = size.width * value;
    final waveAmp = value >= 1 ? 0.0 : 3.0;
    final path = Path()..moveTo(0, size.height);
    path.lineTo(0, size.height * (1 - value));
    for (double x = 0; x <= fillWidth; x += 4) {
      final local = x / math.max(fillWidth, 1);
      final y =
          size.height * (1 - value) +
          math.sin(local * math.pi * 2 + phase) * waveAmp +
          math.sin(local * math.pi * 3 - phase * 0.8) * waveAmp * 0.4;
      path.lineTo(x, y);
    }
    path
      ..lineTo(fillWidth, size.height)
      ..close();
    canvas.drawPath(path, Paint()..color = HydroColors.aquaBlue);
  }

  @override
  bool shouldRepaint(_LiquidPainter oldDelegate) =>
      oldDelegate.value != value || oldDelegate.phase != phase;
}

class HydroMeterDisplay extends StatelessWidget {
  const HydroMeterDisplay({
    required this.reading,
    this.compact = false,
    super.key,
  });

  final String reading;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Semantics(
      label: 'Reading $reading',
      child: ExcludeSemantics(
        child: Row(
          children: List.generate(reading.length, (index) {
            final isRightmost = index == reading.length - 1;
            return Expanded(
              child: Padding(
                padding: EdgeInsets.only(
                  right: index == reading.length - 1 ? 0 : 4,
                ),
                child: Container(
                  height: compact ? 42 : 64,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: isRightmost
                        ? HydroColors.coral
                        : HydroColors.deepNavy,
                    borderRadius: BorderRadius.circular(compact ? 9 : 13),
                    boxShadow: [
                      BoxShadow(
                        color: HydroColors.deepNavy.withValues(alpha: 0.12),
                        blurRadius: compact ? 4 : 8,
                        offset: const Offset(0, 3),
                      ),
                    ],
                  ),
                  child: AnimatedSwitcher(
                    duration: reduceMotion
                        ? Duration.zero
                        : const Duration(milliseconds: 280),
                    switchInCurve: Curves.easeOutCubic,
                    transitionBuilder: (child, animation) => FadeTransition(
                      opacity: animation,
                      child: SlideTransition(
                        position: Tween<Offset>(
                          begin: const Offset(0, 0.24),
                          end: Offset.zero,
                        ).animate(animation),
                        child: child,
                      ),
                    ),
                    child: FittedBox(
                      key: ValueKey('$index:${reading[index]}'),
                      fit: BoxFit.scaleDown,
                      child: Text(
                        reading[index],
                        style: TextStyle(
                          color: HydroColors.white,
                          fontSize: compact ? 23 : 35,
                          fontWeight: FontWeight.w800,
                          fontFeatures: const [FontFeature.tabularFigures()],
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            );
          }),
        ),
      ),
    );
  }
}
