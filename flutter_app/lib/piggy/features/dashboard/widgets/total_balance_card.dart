import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../models/dashboard_models.dart';

class TotalBalanceCard extends StatelessWidget {
  final BalanceSummary balance;
  final PeriodFinancialSummary periodSummary;
  final String periodLabel;
  final bool hideBalance;
  final VoidCallback onToggleHide;

  const TotalBalanceCard({
    super.key,
    required this.balance,
    required this.periodSummary,
    required this.periodLabel,
    required this.hideBalance,
    required this.onToggleHide,
  });

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);
    final emgVal = double.tryParse(balance.emergencyFundBalance) ?? 0.0;

    return PiggyCard(
      backgroundColor: isDark
          ? PiggyColors.cardDark
          : PiggyColors.softPeach.withValues(alpha: 0.30),
      borderColor: isDark
          ? PiggyColors.borderDark
          : PiggyColors.blushPink.withValues(alpha: 0.55),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(
                'Total Available Balance',
                style: PiggyTypography.body(secondary, fontSize: 13, weight: FontWeight.w600),
              ),
              const Spacer(),
              InkWell(
                onTap: onToggleHide,
                borderRadius: BorderRadius.circular(PiggyRadius.pill),
                child: Padding(
                  padding: const EdgeInsets.all(PiggySpacing.xs),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        hideBalance ? Icons.visibility_outlined : Icons.visibility_off_outlined,
                        size: 18,
                        color: secondary,
                      ),
                      const SizedBox(width: PiggySpacing.xs),
                      Text(
                        hideBalance ? 'Show' : 'Hide',
                        style: PiggyTypography.caption(secondary, fontSize: 12),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: PiggySpacing.sm),
          Text(
            hideBalance ? '₹ ••••••' : PiggyFormatter.formatInr(balance.availableBalance),
            style: PiggyTypography.displayAmount(primary, fontSize: 30),
          ),
          const SizedBox(height: PiggySpacing.md),
          Row(
            children: [
              Expanded(
                child: _MiniStat(
                  label: '$periodLabel Income',
                  value: hideBalance
                      ? '₹ ••••'
                      : PiggyFormatter.formatInr(periodSummary.income),
                  color: PiggyColors.income,
                  icon: Icons.south_west_rounded,
                ),
              ),
              const SizedBox(width: PiggySpacing.md),
              Expanded(
                child: _MiniStat(
                  label: '$periodLabel Expenses',
                  value: hideBalance
                      ? '₹ ••••'
                      : PiggyFormatter.formatInr(periodSummary.expenses),
                  color: PiggyColors.expenses,
                  icon: Icons.north_east_rounded,
                ),
              ),
            ],
          ),
          if (emgVal > 0) ...[
            const SizedBox(height: PiggySpacing.md),
            Container(
              padding: const EdgeInsets.symmetric(
                horizontal: PiggySpacing.md,
                vertical: PiggySpacing.xs,
              ),
              decoration: BoxDecoration(
                color: PiggyColors.lavender.withValues(alpha: isDark ? 0.16 : 0.45),
                borderRadius: BorderRadius.circular(PiggyRadius.sm),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.shield_outlined, size: 14, color: PiggyColors.information),
                  const SizedBox(width: PiggySpacing.xs),
                  Text(
                    hideBalance
                        ? 'Emergency fund held separately'
                        : 'Emergency fund (separate): ${PiggyFormatter.formatInr(balance.emergencyFundBalance)}',
                    style: PiggyTypography.caption(primary, fontSize: 11),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _MiniStat extends StatelessWidget {
  final String label;
  final String value;
  final Color color;
  final IconData icon;

  const _MiniStat({
    required this.label,
    required this.value,
    required this.color,
    required this.icon,
  });

  @override
  Widget build(BuildContext context) {
    final secondary = PiggyColors.secondaryTextOf(context);
    return Row(
      children: [
        Container(
          width: 28,
          height: 28,
          decoration: BoxDecoration(
            color: color.withValues(alpha: 0.14),
            borderRadius: BorderRadius.circular(PiggyRadius.sm),
          ),
          child: Icon(icon, size: 15, color: color),
        ),
        const SizedBox(width: PiggySpacing.sm),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: PiggyTypography.caption(secondary),
              ),
              Text(
                value,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: PiggyTypography.monoAmount(color, fontSize: 13),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

