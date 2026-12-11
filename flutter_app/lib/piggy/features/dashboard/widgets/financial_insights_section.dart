import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../models/dashboard_models.dart';

class FinancialInsightsSection extends StatelessWidget {
  final List<FinancialInsightModel> insights;

  const FinancialInsightsSection({super.key, required this.insights});

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return PiggyCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.auto_awesome_outlined, size: 18, color: PiggyColors.coralPink),
              const SizedBox(width: PiggySpacing.sm),
              Text('Financial Insights', style: PiggyTypography.title(primary)),
            ],
          ),
          const SizedBox(height: PiggySpacing.xxs),
          Text(
            'Deterministic observations from your verified records',
            style: PiggyTypography.caption(secondary),
          ),
          if (insights.isEmpty)
            const PiggyEmptyState(
              icon: Icons.insights_outlined,
              title: 'Not enough data for insights',
              message: 'Insights appear automatically as you log income, expenses, budgets, and goals.',
            )
          else ...[
            const SizedBox(height: PiggySpacing.md),
            ...insights.map((item) {
              final (color, icon) = switch (item.severity) {
                'POSITIVE' => (PiggyColors.income, Icons.check_circle_outline_rounded),
                'WARNING' => (PiggyColors.warning, Icons.warning_amber_rounded),
                _ => (PiggyColors.information, Icons.info_outline_rounded),
              };
              return Container(
                margin: const EdgeInsets.only(bottom: PiggySpacing.sm),
                padding: const EdgeInsets.all(PiggySpacing.md),
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.08),
                  borderRadius: BorderRadius.circular(PiggyRadius.md),
                  border: Border.all(color: color.withValues(alpha: 0.25)),
                ),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(icon, size: 18, color: color),
                    const SizedBox(width: PiggySpacing.md),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            item.title,
                            style: PiggyTypography.body(primary, fontSize: 13, weight: FontWeight.w600),
                          ),
                          const SizedBox(height: PiggySpacing.xxs),
                          Text(item.description, style: PiggyTypography.caption(secondary, fontSize: 12)),
                        ],
                      ),
                    ),
                  ],
                ),
              );
            }),
          ],
        ],
      ),
    );
  }
}

