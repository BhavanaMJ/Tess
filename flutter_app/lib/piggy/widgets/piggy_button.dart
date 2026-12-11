import 'package:flutter/material.dart';
import '../theme/piggy_colors.dart';
import '../theme/piggy_spacing.dart';
import '../theme/piggy_typography.dart';

enum PiggyButtonVariant { primary, secondary, income, expense, ghost }

class PiggyButton extends StatelessWidget {
  final String label;
  final IconData? icon;
  final VoidCallback? onPressed;
  final PiggyButtonVariant variant;
  final bool isLoading;
  final bool expanded;

  const PiggyButton({
    super.key,
    required this.label,
    this.icon,
    this.onPressed,
    this.variant = PiggyButtonVariant.primary,
    this.isLoading = false,
    this.expanded = false,
  });

  @override
  Widget build(BuildContext context) {
    final (bg, fg, border) = switch (variant) {
      PiggyButtonVariant.primary => (PiggyColors.coralPink, Colors.white, PiggyColors.coralPink),
      PiggyButtonVariant.secondary => (
          PiggyColors.softPeach.withValues(alpha: 0.45),
          PiggyColors.primaryTextOf(context),
          PiggyColors.borderOf(context),
        ),
      PiggyButtonVariant.income => (
          PiggyColors.income.withValues(alpha: 0.14),
          PiggyColors.income,
          PiggyColors.income.withValues(alpha: 0.35),
        ),
      PiggyButtonVariant.expense => (
          PiggyColors.expenses.withValues(alpha: 0.14),
          PiggyColors.expenses,
          PiggyColors.expenses.withValues(alpha: 0.35),
        ),
      PiggyButtonVariant.ghost => (
          Colors.transparent,
          PiggyColors.coralPink,
          Colors.transparent,
        ),
    };

    final btnChild = isLoading
        ? SizedBox(
            width: 18,
            height: 18,
            child: CircularProgressIndicator(
              strokeWidth: 2,
              valueColor: AlwaysStoppedAnimation<Color>(fg),
            ),
          )
        : Row(
            mainAxisSize: MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              if (icon != null) ...[
                Icon(icon, size: 18, color: fg),
                const SizedBox(width: PiggySpacing.sm),
              ],
              Flexible(
                child: Text(
                  label,
                  overflow: TextOverflow.ellipsis,
                  style: PiggyTypography.body(fg, fontSize: 13, weight: FontWeight.w600),
                ),
              ),
            ],
          );

    final button = Material(
      color: bg,
      borderRadius: BorderRadius.circular(PiggyRadius.md),
      child: InkWell(
        onTap: isLoading ? null : onPressed,
        borderRadius: BorderRadius.circular(PiggyRadius.md),
        child: Container(
          padding: const EdgeInsets.symmetric(
            horizontal: PiggySpacing.md,
            vertical: PiggySpacing.md,
          ),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(PiggyRadius.md),
            border: Border.all(color: border),
          ),
          child: btnChild,
        ),
      ),
    );

    if (expanded) {
      return SizedBox(width: double.infinity, child: button);
    }
    return button;
  }
}

