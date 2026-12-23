import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../controllers/piggy_dashboard_controller.dart';
import '../models/dashboard_models.dart';
import '../services/piggy_api_service.dart';

class BudgetOverviewScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const BudgetOverviewScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<BudgetOverviewScreen> createState() => _BudgetOverviewScreenState();
}

class _BudgetOverviewScreenState extends State<BudgetOverviewScreen> {
  late final PiggyApiService _api;
  List<BudgetPlanModel> _plans = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _api = widget.apiService ?? PiggyApiService();
    _loadPlans();
  }

  Future<void> _loadPlans() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final localBudget = widget.controller.localBudgetRepository;
      final list = localBudget != null
          ? await localBudget.listBudgetPlans()
          : await _api.listBudgetPlans();
      if (mounted) setState(() => _plans = list);
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _showCreateBudgetDialog() async {
    final nameCtrl = TextEditingController(text: 'Monthly Budget');
    final limitCtrl = TextEditingController();
    final foodCtrl = TextEditingController();
    final transCtrl = TextEditingController();
    String budgetType = 'COMBINED';
    String rollover = 'NONE';
    final formKey = GlobalKey<FormState>();

    final now = DateTime.now();
    final start = DateTime(now.year, now.month, 1).toIso8601String().split('T').first;
    final end = DateTime(now.year, now.month + 1, 0).toIso8601String().split('T').first;

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Create Budget Plan'),
          content: Form(
            key: formKey,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  TextFormField(
                    controller: nameCtrl,
                    decoration: const InputDecoration(labelText: 'Budget Name'),
                    validator: (v) => (v == null || v.trim().isEmpty) ? 'Enter a name' : null,
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<String>(
                    initialValue: budgetType,
                    decoration: const InputDecoration(labelText: 'Budget Type'),
                    items: const [
                      DropdownMenuItem(value: 'COMBINED', child: Text('Combined (Overall + Categories)')),
                      DropdownMenuItem(value: 'OVERALL', child: Text('Overall Only')),
                      DropdownMenuItem(value: 'CATEGORY', child: Text('Category Only')),
                    ],
                    onChanged: (v) => setDialogState(() => budgetType = v ?? 'COMBINED'),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  if (budgetType != 'CATEGORY')
                    TextFormField(
                      controller: limitCtrl,
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: const InputDecoration(labelText: 'Overall Monthly Limit (₹)'),
                      validator: (v) {
                        if (budgetType == 'CATEGORY') return null;
                        final val = double.tryParse((v ?? '').trim());
                        return (val == null || val <= 0) ? 'Enter amount > 0' : null;
                      },
                    ),
                  if (budgetType != 'OVERALL') ...[
                    const SizedBox(height: PiggySpacing.sm),
                    TextFormField(
                      controller: foodCtrl,
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: const InputDecoration(labelText: 'Food & Dining Limit (optional ₹)'),
                    ),
                    const SizedBox(height: PiggySpacing.sm),
                    TextFormField(
                      controller: transCtrl,
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: const InputDecoration(labelText: 'Transportation Limit (optional ₹)'),
                    ),
                  ],
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<String>(
                    initialValue: rollover,
                    decoration: const InputDecoration(labelText: 'Rollover Policy'),
                    items: const [
                      DropdownMenuItem(value: 'NONE', child: Text('No Rollover')),
                      DropdownMenuItem(value: 'CARRY_UNUSED', child: Text('Carry Unused Forward')),
                    ],
                    onChanged: (v) => setDialogState(() => rollover = v ?? 'NONE'),
                  ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                if (!(formKey.currentState?.validate() ?? false)) return;
                final cats = <Map<String, dynamic>>[];
                if ((double.tryParse(foodCtrl.text.trim()) ?? 0) > 0) {
                  cats.add({'category': 'Food & Dining', 'limit_amount': foodCtrl.text.trim()});
                }
                if ((double.tryParse(transCtrl.text.trim()) ?? 0) > 0) {
                  cats.add({'category': 'Transportation', 'limit_amount': transCtrl.text.trim()});
                }
                final localBudget = widget.controller.localBudgetRepository;
                if (localBudget != null) {
                  await localBudget.createBudgetPlan(
                    name: nameCtrl.text.trim(),
                    periodType: 'MONTHLY',
                    startDate: start,
                    endDate: end,
                    totalLimit: limitCtrl.text.trim().isEmpty ? '0.00' : limitCtrl.text.trim(),
                    categoryLimits: cats
                        .map((e) => {
                              'category': e['category'].toString(),
                              'limit_amount': e['limit_amount'].toString(),
                            })
                        .toList(),
                  );
                } else {
                  await _api.createBudgetPlan(
                    name: nameCtrl.text.trim(),
                    budgetType: budgetType,
                    startDate: start,
                    endDate: end,
                    overallLimit: limitCtrl.text.trim().isEmpty ? '0.00' : limitCtrl.text.trim(),
                    rolloverPolicy: rollover,
                    categoryLimits: cats
                        .map((e) => {
                              'category': e['category'].toString(),
                              'limit_amount': e['limit_amount'].toString(),
                            })
                        .toList(),
                  );
                }
                if (ctx.mounted) Navigator.pop(ctx);
                await _loadPlans();
              },
              child: const Text('Create'),
            ),
          ],
        ),
      ),
    );
  }

  Color _statusColor(String status) {
    return switch (status) {
      'EXCEEDED' => PiggyColors.expenses,
      'NEAR_LIMIT' || 'APPROACHING' => PiggyColors.warning,
      'PAUSED' || 'ARCHIVED' => PiggyColors.secondaryText,
      _ => PiggyColors.income,
    };
  }

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Budget Planner'),
        actions: [
          IconButton(
            tooltip: 'Create Budget',
            icon: const Icon(Icons.add_rounded),
            onPressed: _showCreateBudgetDialog,
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? PiggyErrorState(message: _error!, onRetry: _loadPlans)
              : _plans.isEmpty
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(PiggySpacing.xl),
                        child: PiggyEmptyState(
                          icon: Icons.account_balance_outlined,
                          title: 'No budget plans yet',
                          message: 'Create a monthly overall or category budget to track spending and alerts.',
                          actionLabel: 'Create Budget',
                          onAction: _showCreateBudgetDialog,
                        ),
                      ),
                    )
                  : RefreshIndicator(
                      onRefresh: _loadPlans,
                      child: ListView.separated(
                        padding: const EdgeInsets.all(PiggySpacing.lg),
                        itemCount: _plans.length,
                        separatorBuilder: (_, __) => const SizedBox(height: PiggySpacing.lg),
                        itemBuilder: (context, index) {
                          final plan = _plans[index];
                          final sColor = _statusColor(plan.status);

                          return Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              PiggyCard(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Row(
                                      children: [
                                        Expanded(
                                          child: Text(plan.name, style: PiggyTypography.title(primary)),
                                        ),
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                          decoration: BoxDecoration(
                                            color: sColor.withValues(alpha: 0.14),
                                            borderRadius: BorderRadius.circular(PiggyRadius.pill),
                                          ),
                                          child: Text(
                                            plan.status,
                                            style: PiggyTypography.caption(sColor, fontSize: 11),
                                          ),
                                        ),
                                        PopupMenuButton<String>(
                                          onSelected: (v) async {
                                            final localBudget = widget.controller.localBudgetRepository;
                                            if (localBudget != null) {
                                              if (v == 'pause') {
                                                await localBudget.updateBudgetPlan(plan.id, status: 'PAUSED');
                                              } else if (v == 'resume') {
                                                await localBudget.updateBudgetPlan(plan.id, status: 'ACTIVE');
                                              } else if (v == 'archive') {
                                                await localBudget.archiveBudgetPlan(plan.id);
                                              }
                                            } else {
                                              if (v == 'pause') await _api.pauseBudgetPlan(plan.id);
                                              if (v == 'resume') await _api.resumeBudgetPlan(plan.id);
                                              if (v == 'archive') await _api.archiveBudgetPlan(plan.id);
                                            }
                                            await _loadPlans();
                                          },
                                          itemBuilder: (_) => [
                                            if (plan.status != 'PAUSED' &&
                                                plan.status != 'ARCHIVED' &&
                                                plan.status != 'COMPLETED')
                                              const PopupMenuItem(value: 'pause', child: Text('Pause')),
                                            if (plan.status == 'PAUSED')
                                              const PopupMenuItem(value: 'resume', child: Text('Resume')),
                                            if (plan.status == 'ARCHIVED')
                                              const PopupMenuItem(value: 'resume', child: Text('Restore')),
                                            if (plan.status != 'ARCHIVED')
                                              const PopupMenuItem(value: 'archive', child: Text('Archive')),
                                          ],
                                        ),
                                      ],
                                    ),
                                    Text(
                                      '${PiggyFormatter.formatIsoDate(plan.startDate)} – ${PiggyFormatter.formatIsoDate(plan.endDate)} · ${plan.remainingDays}d left',
                                      style: PiggyTypography.caption(secondary),
                                    ),
                                    const SizedBox(height: PiggySpacing.md),
                                    Text(
                                      '${PiggyFormatter.formatInr(plan.actualSpending)} / ${PiggyFormatter.formatInr(plan.effectiveLimit)}',
                                      style: PiggyTypography.displayAmount(primary, fontSize: 22),
                                    ),
                                    const SizedBox(height: PiggySpacing.sm),
                                    ClipRRect(
                                      borderRadius: BorderRadius.circular(PiggyRadius.pill),
                                      child: LinearProgressIndicator(
                                        value: plan.progressFraction,
                                        minHeight: 8,
                                        backgroundColor: PiggyColors.borderOf(context),
                                        valueColor: AlwaysStoppedAnimation<Color>(sColor),
                                      ),
                                    ),
                                    const SizedBox(height: PiggySpacing.sm),
                                    Text(
                                      'Remaining: ${PiggyFormatter.formatInr(plan.remainingAmount)} · Safe daily: ${PiggyFormatter.formatInr(plan.recommendedDailyAllowance)}/day',
                                      style: PiggyTypography.caption(secondary),
                                    ),
                                  ],
                                ),
                              ),
                              if (plan.categorySummaries.isNotEmpty) ...[
                                const SizedBox(height: PiggySpacing.md),
                                Text('Category Budgets', style: PiggyTypography.title(primary, fontSize: 14)),
                                const SizedBox(height: PiggySpacing.sm),
                                ...plan.categorySummaries.map((cs) {
                                  final cColor = _statusColor(cs.status);
                                  return Padding(
                                    padding: const EdgeInsets.only(bottom: PiggySpacing.sm),
                                    child: PiggyCard(
                                      padding: const EdgeInsets.all(PiggySpacing.md),
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Row(
                                            children: [
                                              Expanded(
                                                child: Text(cs.category, style: PiggyTypography.body(primary, weight: FontWeight.w600)),
                                              ),
                                              Text(
                                                '${PiggyFormatter.formatInr(cs.actualSpending, showDecimals: false)} / ${PiggyFormatter.formatInr(cs.effectiveLimit, showDecimals: false)}',
                                                style: PiggyTypography.monoAmount(cColor, fontSize: 13),
                                              ),
                                            ],
                                          ),
                                          const SizedBox(height: PiggySpacing.xs),
                                          ClipRRect(
                                            borderRadius: BorderRadius.circular(PiggyRadius.pill),
                                            child: LinearProgressIndicator(
                                              value: cs.progressFraction,
                                              minHeight: 6,
                                              backgroundColor: PiggyColors.borderOf(context),
                                              valueColor: AlwaysStoppedAnimation<Color>(cColor),
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                  );
                                }),
                              ],
                              if (plan.alerts.isNotEmpty) ...[
                                const SizedBox(height: PiggySpacing.sm),
                                PiggyCard(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Text('Budget Alerts', style: PiggyTypography.title(primary, fontSize: 14)),
                                      const SizedBox(height: PiggySpacing.xs),
                                      ...plan.alerts.take(3).map(
                                        (a) => Padding(
                                          padding: const EdgeInsets.symmetric(vertical: 2),
                                          child: Text(
                                            '• ${a.message}',
                                            style: PiggyTypography.caption(PiggyColors.warning, fontSize: 12),
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                            ],
                          );
                        },
                      ),
                    ),
    );
  }
}
