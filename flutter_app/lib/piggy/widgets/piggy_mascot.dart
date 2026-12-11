import 'package:flutter/material.dart';
import '../theme/piggy_colors.dart';

/// Original Piggy Pastel Mascot rendered cleanly with CustomPainter.
/// Zero external asset dependencies; adapts gracefully to size.
class PiggyMascot extends StatelessWidget {
  final double size;

  const PiggyMascot({super.key, this.size = 44});

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size,
      height: size,
      child: CustomPaint(
        painter: _PiggyMascotPainter(
          isDark: Theme.of(context).brightness == Brightness.dark,
        ),
      ),
    );
  }
}

class _PiggyMascotPainter extends CustomPainter {
  final bool isDark;

  _PiggyMascotPainter({required this.isDark});

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final center = Offset(w / 2, h * 0.54);
    final rx = w * 0.39;
    final ry = h * 0.34;

    // Soft pastel halo
    final haloPaint = Paint()
      ..color = isDark
          ? PiggyColors.coralPink.withValues(alpha: 0.16)
          : PiggyColors.softPeach.withValues(alpha: 0.55);
    canvas.drawCircle(Offset(w / 2, h / 2), w * 0.48, haloPaint);

    // Ears
    final earPaint = Paint()..color = PiggyColors.coralPink;
    final leftEar = Path()
      ..moveTo(w * 0.24, h * 0.36)
      ..quadraticBezierTo(w * 0.17, h * 0.15, w * 0.34, h * 0.24)
      ..close();
    final rightEar = Path()
      ..moveTo(w * 0.76, h * 0.36)
      ..quadraticBezierTo(w * 0.83, h * 0.15, w * 0.66, h * 0.24)
      ..close();
    canvas.drawPath(leftEar, earPaint);
    canvas.drawPath(rightEar, earPaint);

    // Coin slot + golden coin
    final coinPaint = Paint()..color = PiggyColors.butterYellow;
    canvas.drawCircle(Offset(w * 0.5, h * 0.19), w * 0.10, coinPaint);
    final coinBorder = Paint()
      ..color = PiggyColors.warning
      ..style = PaintingStyle.stroke
      ..strokeWidth = w * 0.022;
    canvas.drawCircle(Offset(w * 0.5, h * 0.19), w * 0.10, coinBorder);

    // Body / Head
    final bodyPaint = Paint()..color = PiggyColors.blushPink;
    canvas.drawOval(
      Rect.fromCenter(center: center, width: rx * 2, height: ry * 2),
      bodyPaint,
    );

    // Subtle slot line on forehead
    final slotPaint = Paint()
      ..color = PiggyColors.primaryText.withValues(alpha: 0.35)
      ..strokeWidth = w * 0.03
      ..strokeCap = StrokeCap.round;
    canvas.drawLine(
      Offset(w * 0.41, h * 0.25),
      Offset(w * 0.59, h * 0.25),
      slotPaint,
    );

    // Snout
    final snoutPaint = Paint()..color = PiggyColors.softPeach;
    canvas.drawOval(
      Rect.fromCenter(
        center: Offset(w * 0.5, h * 0.61),
        width: w * 0.30,
        height: h * 0.20,
      ),
      snoutPaint,
    );

    // Nostrils
    final nostrilPaint = Paint()..color = PiggyColors.coralPink;
    canvas.drawCircle(Offset(w * 0.44, h * 0.61), w * 0.028, nostrilPaint);
    canvas.drawCircle(Offset(w * 0.56, h * 0.61), w * 0.028, nostrilPaint);

    // Eyes
    final eyePaint = Paint()..color = PiggyColors.primaryText;
    canvas.drawCircle(Offset(w * 0.36, h * 0.47), w * 0.036, eyePaint);
    canvas.drawCircle(Offset(w * 0.64, h * 0.47), w * 0.036, eyePaint);

    // Eye highlights
    final glintPaint = Paint()..color = Colors.white;
    canvas.drawCircle(Offset(w * 0.35, h * 0.455), w * 0.013, glintPaint);
    canvas.drawCircle(Offset(w * 0.63, h * 0.455), w * 0.013, glintPaint);
  }

  @override
  bool shouldRepaint(covariant _PiggyMascotPainter oldDelegate) =>
      oldDelegate.isDark != isDark;
}

