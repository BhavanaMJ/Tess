import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/piggy_colors.dart';
import '../theme/piggy_typography.dart';

/// Signature animated Piggy Pastel Savings Jar visual.
/// Always reflects backend-calculated progress fraction (0.0 .. 1.0).
class InteractiveJarVisual extends StatelessWidget {
  final double progressFraction;
  final String progressPctText;
  final Color fillColor;
  final double size;
  final bool isGoalReached;

  const InteractiveJarVisual({
    super.key,
    required this.progressFraction,
    required this.progressPctText,
    this.fillColor = PiggyColors.coralPink,
    this.size = 96,
    this.isGoalReached = false,
  });

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final primary = PiggyColors.primaryTextOf(context);

    return Semantics(
      label: 'Savings jar $progressPctText full',
      child: SizedBox(
        width: size,
        height: size * 1.18,
        child: TweenAnimationBuilder<double>(
          tween: Tween<double>(begin: 0.0, end: progressFraction.clamp(0.0, 1.0)),
          duration: const Duration(milliseconds: 550),
          curve: Curves.easeOutCubic,
          builder: (context, animatedValue, _) {
            return Stack(
              alignment: Alignment.center,
              children: [
                CustomPaint(
                  size: Size(size, size * 1.18),
                  painter: _JarPainter(
                    fillFraction: animatedValue,
                    fillColor: fillColor,
                    outlineColor: isDark ? PiggyColors.borderDark : PiggyColors.border,
                    lidColor: PiggyColors.softPeach,
                  ),
                ),
                Positioned(
                  bottom: size * 0.24,
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: (isDark ? PiggyColors.bgDark : Colors.white).withValues(alpha: 0.85),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      progressPctText,
                      style: PiggyTypography.monoAmount(primary, fontSize: size * 0.14),
                    ),
                  ),
                ),
                if (isGoalReached)
                  Positioned(
                    top: 0,
                    right: 2,
                    child: Container(
                      padding: const EdgeInsets.all(4),
                      decoration: const BoxDecoration(
                        color: PiggyColors.income,
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(Icons.celebration_rounded, size: 14, color: Colors.white),
                    ),
                  ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _JarPainter extends CustomPainter {
  final double fillFraction;
  final Color fillColor;
  final Color outlineColor;
  final Color lidColor;

  _JarPainter({
    required this.fillFraction,
    required this.fillColor,
    required this.outlineColor,
    required this.lidColor,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;

    // Lid
    final lidRect = RRect.fromRectAndRadius(
      Rect.fromLTWH(w * 0.26, h * 0.06, w * 0.48, h * 0.10),
      const Radius.circular(6),
    );
    canvas.drawRRect(lidRect, Paint()..color = lidColor);
    canvas.drawRRect(
      lidRect,
      Paint()
        ..color = outlineColor
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.5,
    );

    // Jar body
    final bodyRect = RRect.fromRectAndRadius(
      Rect.fromLTWH(w * 0.14, h * 0.17, w * 0.72, h * 0.78),
      Radius.circular(w * 0.16),
    );

    canvas.save();
    canvas.clipRRect(bodyRect);

    // Liquid fill
    if (fillFraction > 0) {
      final bodyTop = h * 0.17;
      final bodyHeight = h * 0.78;
      final fillH = bodyHeight * fillFraction;
      final topY = bodyTop + bodyHeight - fillH;

      final wavePath = Path()..moveTo(w * 0.10, h);
      wavePath.lineTo(w * 0.10, topY);
      for (double x = w * 0.10; x <= w * 0.90; x += 4) {
        final waveY = topY + math.sin((x / w) * math.pi * 2) * 2.5;
        wavePath.lineTo(x, waveY);
      }
      wavePath.lineTo(w * 0.90, h);
      wavePath.close();

      canvas.drawPath(
        wavePath,
        Paint()..color = fillColor.withValues(alpha: 0.72),
      );
    }

    canvas.restore();

    // Jar outline
    canvas.drawRRect(
      bodyRect,
      Paint()
        ..color = outlineColor
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.0,
    );
  }

  @override
  bool shouldRepaint(covariant _JarPainter oldDelegate) =>
      oldDelegate.fillFraction != fillFraction ||
      oldDelegate.fillColor != fillColor ||
      oldDelegate.outlineColor != outlineColor;
}

