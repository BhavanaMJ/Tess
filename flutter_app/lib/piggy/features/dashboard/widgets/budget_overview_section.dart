import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../models/dashboard_models.dart';

class BudgetOverviewSection extends StatelessWidget {
  final BudgetOverviewModel budget;
  final bool hideBalance;
  final VoidCallback onOpenBudgetPlanner;

  const BudgetOverviewSection({
    super.key,
    required this.budget,
    required this.hideBalance,
    required this.onOpenBudgetPlanner,
  });

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);
    final utilVal = (double.tryParse(budget.utilizationPct) ?? 0.0) / 100.0;

    final (statusColor, statusLabel) = switch (budget.warningState) {
      'EXCEEDED' => (PiggyColors.expenses, 'Over Budget'),
      'WARNING' => (PiggyColors.warning, 'Near Limit'),
      'NORMAL' => (PiggyColors.income, 'On Track'),
      _ => (PiggyColors.secondaryText, 'Not Set'),
    };

    return PiggyCard(
      onTap: onOpenBudgetPlanner,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Budget Overview', style: PiggyTypography.title(primary)),
                    const SizedBox(height: PiggySpacing.xxs),
                    Text(
                      'Period: ${budget.periodMonth}',
                      style: PiggyTypography.caption(secondary),
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: PiggySpacing.sm,
                  vertical: PiggySpacing.xs,
                ),
                decoration: BoxDecoration(
                  color: statusColor.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(PiggyRadius.pill),
                ),
                child: Text(
                  statusLabel,
                  style: PiggyTypography.caption(statusColor, fontSize: 11),
                ),
              ),
            ],
          ),
          if (!budget.hasBudget)
            PiggyEmptyState(
              icon: Icons.account_balance_outlined,
              title: 'Budget Planner not configured',
              message: 'Set a monthly budget to monitor spending limits and category alerts.',
              actionLabel: 'Set Monthly Budget',
              onAction: onOpenBudgetPlanner,
            )
          else ...[
            const SizedBox(height: PiggySpacing.md),
            Row(
              children: [
                Expanded(
                  child: _BudgetStat(
                    label: 'Budget',
                    value: hideBalance ? '₹ ••••' : PiggyFormatter.formatInr(budget.overallBudget, showDecimals: false),
                  ),
                ),
                Expanded(
                  child: _BudgetStat(
                    label: 'Spent',
                    value: hideBalance ? '₹ ••••' : PiggyFormatter.formatInr(budget.actualSpending, showDecimals: false),
                    color: statusColor,
                  ),
                ),
                Expanded(
                  child: _BudgetStat(
                    label: 'Remaining',
                    value: hideBalance ? '₹ ••••' : PiggyFormatter.formatInr(budget.remainingAmount, showDecimals: false),
                  ),
                ),
              ],
            ),
            const SizedBox(height: PiggySpacing.md),
            ClipRRect(
              borderRadius: BorderRadius.circular(PiggyRadius.pill),
              child: LinearProgressIndicator(
                value: utilVal.clamp(0.0, 1.0),
                minHeight: 8,
                backgroundColor: PiggyColors.borderOf(context),
                valueColor: AlwaysStoppedAnimation<Color>(statusColor),
              ),
            ),
            const SizedBox(height: PiggySpacing.xs),
            Text(
              '${PiggyFormatter.formatPercentage(budget.utilizationPct)} utilized',
              style: PiggyTypography.caption(secondary),
            ),
            if (budget.categoryHighlights.isNotEmpty) ...[
              const SizedBox(height: PiggySpacing.md),
              Wrap(
                spacing: PiggySpacing.sm,
                runSpacing: PiggySpacing.xs,
                children: budget.categoryHighlights.take(4).map((c) {
                  return Chip(
                    materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                    visualDensity: VisualDensity.compact,
                    label: Text(
                      '${c.category}: ${hideBalance ? '₹ •••' : PiggyFormatter.formatInr(c.actualSpending, showDecimals: false)}',
                      style: PiggyTypography.caption(primary, fontSize: 11),
                    ),
                  );
                }).toList(),
              ),
            ],
          ],
        ],
      ),
    );
  }
}

class _BudgetStat extends StatelessWidget {
  final String label;
  final String value;
  final Color? color;

  const _BudgetStat({required this.label, required this.value, this.color});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: PiggyTypography.caption(PiggyColors.secondaryTextOf(context))),
        const SizedBox(height: PiggySpacing.xxs),
        Text(
          value,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: PiggyTypography.monoAmount(
            color ?? PiggyColors.primaryTextOf(context),
            fontSize: 14,
          ),
        ),
      ],
    );
  }
}

