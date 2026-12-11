import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../models/dashboard_models.dart';

class SavingsGoalsSection extends StatelessWidget {
  final SavingsGoalsOverview overview;
  final bool hideBalance;
  final VoidCallback onViewAll;
  final VoidCallback onCreateGoal;
  final ValueChanged<SavingsJarModel> onGoalTap;

  const SavingsGoalsSection({
    super.key,
    required this.overview,
    required this.hideBalance,
    required this.onViewAll,
    required this.onCreateGoal,
    required this.onGoalTap,
  });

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
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Savings Goals', style: PiggyTypography.title(primary)),
                    const SizedBox(height: PiggySpacing.xxs),
                    Text(
                      overview.activeCount > 0
                          ? '${overview.activeCount} active jar(s) · ${PiggyFormatter.formatPercentage(overview.overallProgressPct)} overall'
                          : 'Track your savings jars',
                      style: PiggyTypography.caption(secondary),
                    ),
                  ],
                ),
              ),
              TextButton(
                onPressed: onViewAll,
                child: const Text('View all'),
              ),
            ],
          ),
          if (overview.jars.isEmpty)
            PiggyEmptyState(
              icon: Icons.savings_outlined,
              title: 'No savings jars yet',
              message: 'Create a goal jar to track real progress toward your milestones.',
              actionLabel: 'Create Goal',
              onAction: onCreateGoal,
            )
          else ...[
            const SizedBox(height: PiggySpacing.md),
            ...overview.jars.map(
              (jar) => Padding(
                padding: const EdgeInsets.only(bottom: PiggySpacing.md),
                child: InkWell(
                  onTap: () => onGoalTap(jar),
                  borderRadius: BorderRadius.circular(PiggyRadius.sm),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              jar.name,
                              style: PiggyTypography.body(primary, fontSize: 14, weight: FontWeight.w600),
                            ),
                          ),
                          Text(
                            PiggyFormatter.formatPercentage(jar.progressPct),
                            style: PiggyTypography.monoAmount(PiggyColors.income, fontSize: 13),
                          ),
                        ],
                      ),
                      const SizedBox(height: PiggySpacing.xs),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(PiggyRadius.pill),
                        child: LinearProgressIndicator(
                          value: jar.progressFraction,
                          minHeight: 8,
                          backgroundColor: PiggyColors.borderOf(context),
                          valueColor: const AlwaysStoppedAnimation<Color>(PiggyColors.coralPink),
                        ),
                      ),
                      const SizedBox(height: PiggySpacing.xs),
                      Row(
                        children: [
                          Text(
                            hideBalance
                                ? '₹ •••• / ₹ ••••'
                                : '${PiggyFormatter.formatInr(jar.savedAmount, showDecimals: false)} of ${PiggyFormatter.formatInr(jar.targetAmount, showDecimals: false)}',
                            style: PiggyTypography.caption(secondary),
                          ),
                          const Spacer(),
                          if (jar.estimatedCompletionDate != null)
                            Text(
                              'Est. ${PiggyFormatter.formatIsoDate(jar.estimatedCompletionDate!)}',
                              style: PiggyTypography.caption(PiggyColors.information),
                            ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

