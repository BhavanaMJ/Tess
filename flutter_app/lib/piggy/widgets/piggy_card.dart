import 'package:flutter/material.dart';
import '../theme/piggy_colors.dart';
import '../theme/piggy_spacing.dart';

/// Reusable Piggy Pastel Card with consistent border, radius, and padding.
class PiggyCard extends StatelessWidget {
  final Widget child;
  final EdgeInsetsGeometry? padding;
  final Color? backgroundColor;
  final Color? borderColor;
  final VoidCallback? onTap;
  final double borderRadius;

  const PiggyCard({
    super.key,
    required this.child,
    this.padding,
    this.backgroundColor,
    this.borderColor,
    this.onTap,
    this.borderRadius = PiggyRadius.lg,
  });

  @override
  Widget build(BuildContext context) {
    final bg = backgroundColor ?? PiggyColors.cardOf(context);
    final border = borderColor ?? PiggyColors.borderOf(context);

    final content = Container(
      padding: padding ?? const EdgeInsets.all(PiggySpacing.lg),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(borderRadius),
        border: Border.all(color: border, width: 1),
      ),
      child: child,
    );

    if (onTap == null) return content;

    return Material(
      color: Colors.transparent,
      borderRadius: BorderRadius.circular(borderRadius),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(borderRadius),
        child: content,
      ),
    );
  }
}

