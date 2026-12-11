import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../models/dashboard_models.dart';

class UpcomingBillsSection extends StatelessWidget {
  final List<BillModel> bills;
  final bool hideBalance;
  final ValueChanged<BillModel> onBillTap;

  const UpcomingBillsSection({
    super.key,
    required this.bills,
    required this.hideBalance,
    required this.onBillTap,
  });

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return PiggyCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Upcoming Bills', style: PiggyTypography.title(primary)),
          const SizedBox(height: PiggySpacing.xxs),
          Text(
            'Scheduled & due obligations (manual confirmation only)',
            style: PiggyTypography.caption(secondary),
          ),
          if (bills.isEmpty)
            const PiggyEmptyState(
              icon: Icons.event_note_outlined,
              title: 'No upcoming bills',
              message: 'Financial calendar bills will appear here when scheduled.',
            )
          else ...[
            const SizedBox(height: PiggySpacing.md),
            ...bills.take(5).map((bill) {
              final (badgeColor, badgeText) = switch (bill.effectiveStatus) {
                'OVERDUE' => (PiggyColors.expenses, 'OVERDUE'),
                'CONFIRMED' => (PiggyColors.information, 'CONFIRMED'),
                'PAID' => (PiggyColors.income, 'PAID'),
                _ => (PiggyColors.warning, 'SCHEDULED'),
              };

              return InkWell(
                onTap: () => onBillTap(bill),
                borderRadius: BorderRadius.circular(PiggyRadius.sm),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: PiggySpacing.sm),
                  child: Row(
                    children: [
                      Container(
                        width: 36,
                        height: 36,
                        decoration: BoxDecoration(
                          color: badgeColor.withValues(alpha: 0.14),
                          borderRadius: BorderRadius.circular(PiggyRadius.sm),
                        ),
                        child: Icon(Icons.receipt_long_outlined, size: 18, color: badgeColor),
                      ),
                      const SizedBox(width: PiggySpacing.md),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              bill.name,
                              style: PiggyTypography.body(primary, fontSize: 14, weight: FontWeight.w600),
                            ),
                            Text(
                              'Due ${PiggyFormatter.formatIsoDate(bill.dueDate)}',
                              style: PiggyTypography.caption(secondary),
                            ),
                          ],
                        ),
                      ),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Text(
                            hideBalance ? '₹ ••••' : PiggyFormatter.formatInr(bill.amount),
                            style: PiggyTypography.monoAmount(primary, fontSize: 13),
                          ),
                          const SizedBox(height: PiggySpacing.xxs),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                            decoration: BoxDecoration(
                              color: badgeColor.withValues(alpha: 0.14),
                              borderRadius: BorderRadius.circular(PiggyRadius.pill),
                            ),
                            child: Text(
                              badgeText,
                              style: PiggyTypography.caption(badgeColor, fontSize: 10),
                            ),
                          ),
                        ],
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

