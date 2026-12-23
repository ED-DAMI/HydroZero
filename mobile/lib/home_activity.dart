import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import 'hydro_theme.dart';
import 'models.dart';

/// Counts saved prediction results by calendar day for the seven-day window
/// ending on [through]. This is activity data, not water consumption.
List<int> weeklyReadingActivity(
  Iterable<HistoryEntry> entries, {
  required DateTime through,
  bool verifiedOnly = false,
}) {
  final endDay = DateTime.utc(through.year, through.month, through.day);
  final firstDay = endDay.subtract(const Duration(days: 6));
  final counts = List<int>.filled(7, 0);

  for (final entry in entries) {
    if (verifiedOnly && !entry.isVerified) continue;
    final localDate = entry.createdAt.toLocal();
    final entryDay = DateTime.utc(
      localDate.year,
      localDate.month,
      localDate.day,
    );
    final index = entryDay.difference(firstDay).inDays;
    if (index >= 0 && index < counts.length) counts[index]++;
  }
  return counts;
}

class HydroActivitySparkline extends StatelessWidget {
  const HydroActivitySparkline({required this.values, super.key});

  final List<int> values;

  @override
  Widget build(BuildContext context) => Semantics(
    label: 'Saved reading activity over seven days',
    child: CustomPaint(
      painter: _ActivitySparklinePainter(values),
      child: const SizedBox.expand(),
    ),
  );
}

class _ActivitySparklinePainter extends CustomPainter {
  const _ActivitySparklinePainter(this.values);

  final List<int> values;

  @override
  void paint(Canvas canvas, Size size) {
    if (values.isEmpty || size.isEmpty) return;

    final maxValue = math.max(1, values.reduce(math.max)).toDouble();
    final inset = 3.0;
    final width = math.max(0.0, size.width - inset * 2);
    final height = math.max(0.0, size.height - inset * 2);
    final points = <Offset>[];
    for (var index = 0; index < values.length; index++) {
      final x = inset + width * index / math.max(1, values.length - 1);
      final y = inset + height * (1 - values[index] / maxValue);
      points.add(Offset(x, y));
    }

    final line = Path()..moveTo(points.first.dx, points.first.dy);
    for (var index = 1; index < points.length; index++) {
      final previous = points[index - 1];
      final current = points[index];
      final middleX = (previous.dx + current.dx) / 2;
      line.quadraticBezierTo(middleX, previous.dy, middleX, current.dy);
      line.lineTo(current.dx, current.dy);
    }

    final area = Path.from(line)
      ..lineTo(points.last.dx, size.height - inset)
      ..lineTo(points.first.dx, size.height - inset)
      ..close();
    final color = HydroColors.primaryBlue;
    canvas.drawPath(
      area,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [color.withValues(alpha: .24), color.withValues(alpha: .015)],
        ).createShader(Offset.zero & size),
    );
    canvas.drawPath(
      line,
      Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );

    final last = points.last;
    canvas.drawCircle(last, 3, Paint()..color = HydroColors.white);
    canvas.drawCircle(
      last,
      2,
      Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.5,
    );
  }

  @override
  bool shouldRepaint(covariant _ActivitySparklinePainter oldDelegate) =>
      !listEquals(values, oldDelegate.values);

  bool listEquals(List<int> left, List<int> right) {
    if (identical(left, right)) return true;
    if (left.length != right.length) return false;
    for (var index = 0; index < left.length; index++) {
      if (left[index] != right[index]) return false;
    }
    return true;
  }
}
