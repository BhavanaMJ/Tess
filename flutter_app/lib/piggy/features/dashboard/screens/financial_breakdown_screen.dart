import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../models/dashboard_models.dart';
import '../widgets/financial_summary_grid.dart';

class FinancialBreakdownScreen extends StatelessWidget {
  final SummaryMetricType metricType;
  final PiggyDashboardData data;

  const FinancialBreakdownScreen({
    super.key,
    required this.metricType,
    required this.data,
  });

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    final (title, value, formulaNote) = switch (metricType) {
      SummaryMetricType.income => (
          'Income Breakdown',
          PiggyFormatter.formatInr(data.summaries.income),
          'Sum of verified INCOME entries in ${data.period.label}. Excludes transfers and savings allocations.',
        ),
      SummaryMetricType.expenses => (
          'Expense Breakdown',
          PiggyFormatter.formatInr(data.summaries.expenses),
          'Sum of verified EXPENSE entries in ${data.period.label}.',
        ),
      SummaryMetricType.netSavings => (
          'Net Savings Breakdown',
          PiggyFormatter.formatInr(data.summaries.netSavings),
          'Net savings = Total income − Total expenses (${data.period.label}).',
        ),
      SummaryMetricType.savingsRate => (
          'Savings Rate Breakdown',
          PiggyFormatter.formatPercentage(data.summaries.savingsRate),
          'Savings rate = (Net savings ÷ Total income) × 100.',
        ),
    };

    return Scaffold(
      appBar: AppBar(title: Text(title)),
      body: ListView(
        padding: const EdgeInsets.all(PiggySpacing.lg),
        children: [
          PiggyCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(data.period.label, style: PiggyTypography.caption(secondary)),
                const SizedBox(height: PiggySpacing.xs),
                Text(value, style: PiggyTypography.displayAmount(primary, fontSize: 28)),
                const SizedBox(height: PiggySpacing.sm),
                Text(formulaNote, style: PiggyTypography.body(secondary)),
              ],
            ),
          ),
          const SizedBox(height: PiggySpacing.lg),
          Text('Category Spending', style: PiggyTypography.title(primary)),
          const SizedBox(height: PiggySpacing.sm),
          if (data.categoryBreakdown.isEmpty)
            const PiggyCard(
              child: PiggyEmptyState(
                icon: Icons.pie_chart_outline_rounded,
                title: 'No category breakdown available',
                message: 'No expenses were recorded in this reporting period.',
              ),
            )
          else
            PiggyCard(
              child: Column(
                children: data.categoryBreakdown.entries.map((e) {
                  return Padding(
                    padding: const EdgeInsets.symmetric(vertical: PiggySpacing.sm),
                    child: Row(
                      children: [
                        Expanded(
                          child: Text(
                            e.key,
                            style: PiggyTypography.body(primary, fontSize: 14, weight: FontWeight.w500),
                          ),
                        ),
                        Text(
                          PiggyFormatter.formatInr(e.value),
                          style: PiggyTypography.monoAmount(PiggyColors.expenses, fontSize: 14),
                        ),
                      ],
                    ),
                  );
                }).toList(),
              ),
            ),
        ],
      ),
    );
  }
}

