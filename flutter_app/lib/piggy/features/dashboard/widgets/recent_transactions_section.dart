import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_button.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../models/dashboard_models.dart';

class RecentTransactionsSection extends StatelessWidget {
  final List<TransactionModel> transactions;
  final bool hideBalance;
  final VoidCallback onViewAll;
  final VoidCallback onQuickAddIncome;
  final VoidCallback onQuickAddExpense;
  final ValueChanged<TransactionModel> onTransactionTap;

  const RecentTransactionsSection({
    super.key,
    required this.transactions,
    required this.hideBalance,
    required this.onViewAll,
    required this.onQuickAddIncome,
    required this.onQuickAddExpense,
    required this.onTransactionTap,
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
                child: Text('Recent Transactions', style: PiggyTypography.title(primary)),
              ),
              TextButton(
                onPressed: onViewAll,
                child: const Text('View all'),
              ),
            ],
          ),
          const SizedBox(height: PiggySpacing.sm),
          Row(
            children: [
              Expanded(
                child: PiggyButton(
                  label: 'Add Income',
                  icon: Icons.add_circle_outline_rounded,
                  variant: PiggyButtonVariant.income,
                  onPressed: onQuickAddIncome,
                ),
              ),
              const SizedBox(width: PiggySpacing.md),
              Expanded(
                child: PiggyButton(
                  label: 'Add Expense',
                  icon: Icons.remove_circle_outline_rounded,
                  variant: PiggyButtonVariant.expense,
                  onPressed: onQuickAddExpense,
                ),
              ),
            ],
          ),
          if (transactions.isEmpty)
            const PiggyEmptyState(
              icon: Icons.receipt_outlined,
              title: 'No transactions yet',
              message: 'Use Add Income or Add Expense above to record your first entry.',
            )
          else ...[
            const SizedBox(height: PiggySpacing.md),
            ...transactions.take(6).map((tx) {
              final (color, icon, signPrefix) = switch (tx.transactionType) {
                'INCOME' => (PiggyColors.income, Icons.south_west_rounded, '+'),
                'EXPENSE' => (PiggyColors.expenses, Icons.north_east_rounded, '-'),
                'SAVINGS_ALLOCATION' => (PiggyColors.information, Icons.savings_outlined, ''),
                _ => (PiggyColors.secondaryText, Icons.swap_horiz_rounded, ''),
              };

              final subtitleParts = <String>[
                tx.category,
                PiggyFormatter.formatIsoDate(tx.transactionDate),
                if (tx.paymentMethod != null && tx.paymentMethod!.isNotEmpty)
                  tx.paymentMethod!,
              ];

              return InkWell(
                onTap: () => onTransactionTap(tx),
                borderRadius: BorderRadius.circular(PiggyRadius.sm),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: PiggySpacing.sm),
                  child: Row(
                    children: [
                      Container(
                        width: 36,
                        height: 36,
                        decoration: BoxDecoration(
                          color: color.withValues(alpha: 0.14),
                          borderRadius: BorderRadius.circular(PiggyRadius.sm),
                        ),
                        child: Icon(icon, size: 18, color: color),
                      ),
                      const SizedBox(width: PiggySpacing.md),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              tx.title,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: PiggyTypography.body(primary, fontSize: 14, weight: FontWeight.w600),
                            ),
                            Text(
                              subtitleParts.join(' · '),
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: PiggyTypography.caption(secondary),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: PiggySpacing.sm),
                      Text(
                        hideBalance
                            ? '₹ ••••'
                            : '$signPrefix${PiggyFormatter.formatInr(tx.amount)}',
                        style: PiggyTypography.monoAmount(color, fontSize: 13),
                      ),
                    ],
                  ),
                ),
              );
            }),
          ],
        ],
      ),
    );
  }
}

