import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../models/dashboard_models.dart';

enum SummaryMetricType { income, expenses, netSavings, savingsRate }

class FinancialSummaryGrid extends StatelessWidget {
  final PeriodFinancialSummary summary;
  final bool hideBalance;
  final ValueChanged<SummaryMetricType> onCardTap;

  const FinancialSummaryGrid({
    super.key,
    required this.summary,
    required this.hideBalance,
    required this.onCardTap,
  });

  @override
  Widget build(BuildContext context) {
    final netVal = double.tryParse(summary.netSavings) ?? 0.0;
    final rateVal = double.tryParse(summary.savingsRate) ?? 0.0;

    return Column(
      children: [
        Row(
          children: [
            Expanded(
              child: _SummaryCard(
                title: 'Monthly Income',
                value: hideBalance ? '₹ ••••' : PiggyFormatter.formatInr(summary.income),
                subtitle: 'Tap for breakdown',
                accent: PiggyColors.income,
                icon: Icons.trending_up_rounded,
                onTap: () => onCardTap(SummaryMetricType.income),
              ),
            ),
            const SizedBox(width: PiggySpacing.md),
            Expanded(
              child: _SummaryCard(
                title: 'Monthly Expenses',
                value: hideBalance ? '₹ ••••' : PiggyFormatter.formatInr(summary.expenses),
                subtitle: 'Tap for breakdown',
                accent: PiggyColors.expenses,
                icon: Icons.trending_down_rounded,
                onTap: () => onCardTap(SummaryMetricType.expenses),
              ),
            ),
          ],
        ),
        const SizedBox(height: PiggySpacing.md),
        Row(
          children: [
            Expanded(
              child: _SummaryCard(
                title: 'Net Savings',
                value: hideBalance ? '₹ ••••' : PiggyFormatter.formatInr(summary.netSavings),
                subtitle: netVal < 0 ? 'Deficit this period' : 'Retained cashflow',
                accent: netVal < 0 ? PiggyColors.expenses : PiggyColors.information,
                icon: Icons.account_balance_wallet_outlined,
                onTap: () => onCardTap(SummaryMetricType.netSavings),
              ),
            ),
            const SizedBox(width: PiggySpacing.md),
            Expanded(
              child: _SummaryCard(
                title: 'Savings Rate',
                value: PiggyFormatter.formatPercentage(summary.savingsRate),
                subtitle: rateVal >= 20 ? 'Healthy pace' : 'Of period income',
                accent: rateVal < 0 ? PiggyColors.expenses : PiggyColors.coralPink,
                icon: Icons.pie_chart_outline_rounded,
                onTap: () => onCardTap(SummaryMetricType.savingsRate),
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _SummaryCard extends StatelessWidget {
  final String title;
  final String value;
  final String subtitle;
  final Color accent;
  final IconData icon;
  final VoidCallback onTap;

  const _SummaryCard({
    required this.title,
    required this.value,
    required this.subtitle,
    required this.accent,
    required this.icon,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return PiggyCard(
      onTap: onTap,
      padding: const EdgeInsets.all(PiggySpacing.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 28,
                height: 28,
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(PiggyRadius.sm),
                ),
                child: Icon(icon, size: 16, color: accent),
              ),
              const Spacer(),
              Icon(Icons.chevron_right_rounded, size: 16, color: secondary),
            ],
          ),
          const SizedBox(height: PiggySpacing.sm),
          Text(title, style: PiggyTypography.caption(secondary, fontSize: 12)),
          const SizedBox(height: PiggySpacing.xs),
          Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: PiggyTypography.monoAmount(primary, fontSize: 16, weight: FontWeight.w700),
          ),
          const SizedBox(height: PiggySpacing.xxs),
          Text(
            subtitle,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: PiggyTypography.caption(secondary, fontSize: 11),
          ),
        ],
      ),
    );
  }
}

