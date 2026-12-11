import 'package:flutter/material.dart';
import '../theme/piggy_colors.dart';
import '../theme/piggy_spacing.dart';
import '../theme/piggy_typography.dart';
import 'piggy_button.dart';
import 'piggy_card.dart';

class PiggyEmptyState extends StatelessWidget {
  final IconData icon;
  final String title;
  final String message;
  final String? actionLabel;
  final VoidCallback? onAction;

  const PiggyEmptyState({
    super.key,
    required this.icon,
    required this.title,
    required this.message,
    this.actionLabel,
    this.onAction,
  });

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: PiggySpacing.lg),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: PiggyColors.lavender.withValues(alpha: 0.35),
              shape: BoxShape.circle,
            ),
            child: Icon(icon, color: PiggyColors.coralPink, size: 22),
          ),
          const SizedBox(height: PiggySpacing.md),
          Text(title, style: PiggyTypography.title(primary), textAlign: TextAlign.center),
          const SizedBox(height: PiggySpacing.xs),
          Text(
            message,
            style: PiggyTypography.body(secondary),
            textAlign: TextAlign.center,
          ),
          if (actionLabel != null && onAction != null) ...[
            const SizedBox(height: PiggySpacing.md),
            PiggyButton(
              label: actionLabel!,
              onPressed: onAction,
              variant: PiggyButtonVariant.secondary,
            ),
          ],
        ],
      ),
    );
  }
}

class PiggyErrorState extends StatelessWidget {
  final String message;
  final VoidCallback onRetry;

  const PiggyErrorState({
    super.key,
    required this.message,
    required this.onRetry,
  });

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(PiggySpacing.xl),
        child: PiggyCard(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.cloud_off_rounded, color: PiggyColors.expenses, size: 40),
              const SizedBox(height: PiggySpacing.md),
              Text(
                'Could not load your Piggy dashboard',
                style: PiggyTypography.title(PiggyColors.primaryTextOf(context)),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: PiggySpacing.xs),
              Text(
                message,
                style: PiggyTypography.body(PiggyColors.secondaryTextOf(context)),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: PiggySpacing.lg),
              PiggyButton(
                label: 'Retry',
                icon: Icons.refresh_rounded,
                onPressed: onRetry,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class PiggyLoadingSkeleton extends StatelessWidget {
  const PiggyLoadingSkeleton({super.key});

  @override
  Widget build(BuildContext context) {
    final tint = PiggyColors.borderOf(context).withValues(alpha: 0.6);
    Widget box(double h, {double? w}) => Container(
          height: h,
          width: w,
          decoration: BoxDecoration(
            color: tint,
            borderRadius: BorderRadius.circular(PiggyRadius.md),
          ),
        );

    return ListView(
      padding: const EdgeInsets.all(PiggySpacing.lg),
      children: [
        box(52),
        const SizedBox(height: PiggySpacing.lg),
        box(140),
        const SizedBox(height: PiggySpacing.lg),
        Row(
          children: [
            Expanded(child: box(92)),
            const SizedBox(width: PiggySpacing.md),
            Expanded(child: box(92)),
          ],
        ),
        const SizedBox(height: PiggySpacing.md),
        Row(
          children: [
            Expanded(child: box(92)),
            const SizedBox(width: PiggySpacing.md),
            Expanded(child: box(92)),
          ],
        ),
        const SizedBox(height: PiggySpacing.lg),
        box(220),
        const SizedBox(height: PiggySpacing.lg),
        box(160),
      ],
    );
  }
}

