import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_button.dart';
import '../../../widgets/piggy_card.dart';
import '../controllers/piggy_dashboard_controller.dart';

class BudgetOverviewScreen extends StatelessWidget {
  final PiggyDashboardController controller;

  const BudgetOverviewScreen({super.key, required this.controller});

  Future<void> _showSetBudgetDialog(BuildContext context, String periodMonth, String current) async {
    final amountCtrl = TextEditingController(
      text: (double.tryParse(current) ?? 0) > 0 ? current : '',
    );
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Set Budget ($periodMonth)'),
        content: Form(
          key: formKey,
          child: TextFormField(
            controller: amountCtrl,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Overall Monthly Budget (₹)'),
            validator: (v) {
              final val = double.tryParse((v ?? '').trim());
              return (val == null || val <= 0) ? 'Enter amount > 0' : null;
            },
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              await controller.saveBudget(
                periodMonth: periodMonth,
                budgetAmount: amountCtrl.text.trim(),
              );
              if (ctx.mounted) Navigator.pop(ctx);
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final budget = controller.data?.budget;
        final primary = PiggyColors.primaryTextOf(context);
        final secondary = PiggyColors.secondaryTextOf(context);

        return Scaffold(
          appBar: AppBar(title: const Text('Budget Overview')),
          body: budget == null
              ? const Center(child: CircularProgressIndicator())
              : ListView(
                  padding: const EdgeInsets.all(PiggySpacing.lg),
                  children: [
                    PiggyCard(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Monthly Budget (${budget.periodMonth})',
                            style: PiggyTypography.title(primary),
                          ),
                          const SizedBox(height: PiggySpacing.sm),
                          if (!budget.hasBudget)
                            Text(
                              'Full Budget Planner module is not yet enabled. You can configure your overall monthly budget target here.',
                              style: PiggyTypography.body(secondary),
                            )
                          else ...[
                            Text(
                              PiggyFormatter.formatInr(budget.overallBudget),
                              style: PiggyTypography.displayAmount(primary, fontSize: 26),
                            ),
                            const SizedBox(height: PiggySpacing.sm),
                            Text(
                              'Spent: ${PiggyFormatter.formatInr(budget.actualSpending)} · Remaining: ${PiggyFormatter.formatInr(budget.remainingAmount)}',
                              style: PiggyTypography.body(secondary),
                            ),
                          ],
                          const SizedBox(height: PiggySpacing.lg),
                          PiggyButton(
                            label: budget.hasBudget ? 'Update Monthly Budget' : 'Set Monthly Budget',
                            expanded: true,
                            onPressed: () => _showSetBudgetDialog(
                              context,
                              budget.periodMonth,
                              budget.overallBudget,
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (budget.categoryHighlights.isNotEmpty) ...[
                      const SizedBox(height: PiggySpacing.lg),
                      Text('Category Spending', style: PiggyTypography.title(primary)),
                      const SizedBox(height: PiggySpacing.sm),
                      PiggyCard(
                        child: Column(
                          children: budget.categoryHighlights.map((c) {
                            return Padding(
                              padding: const EdgeInsets.symmetric(vertical: PiggySpacing.sm),
                              child: Row(
                                children: [
                                  Expanded(
                                    child: Text(c.category, style: PiggyTypography.body(primary, fontSize: 14)),
                                  ),
                                  Text(
                                    PiggyFormatter.formatInr(c.actualSpending),
                                    style: PiggyTypography.monoAmount(primary, fontSize: 14),
                                  ),
                                ],
                              ),
                            );
                          }).toList(),
                        ),
                      ),
                    ],
                  ],
                ),
        );
      },
    );
  }
}

