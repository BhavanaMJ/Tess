import 'package:flutter/material.dart';
import '../../../../core/auth/auth_service.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_button.dart';
import '../../../widgets/piggy_state_views.dart';
import '../controllers/piggy_dashboard_controller.dart';
import '../models/dashboard_models.dart';
import '../services/piggy_api_service.dart';
import '../widgets/budget_overview_section.dart';
import '../widgets/dashboard_header.dart';
import '../widgets/financial_insights_section.dart';
import '../widgets/financial_summary_grid.dart';
import '../widgets/income_expense_chart_card.dart';
import '../widgets/quick_add_transaction_sheet.dart';
import '../widgets/recent_transactions_section.dart';
import '../widgets/savings_goals_section.dart';
import '../widgets/total_balance_card.dart';
import '../widgets/upcoming_bills_section.dart';
import 'budget_overview_screen.dart';
import 'financial_breakdown_screen.dart';
import 'piggy_settings_screen.dart';
import 'savings_goals_screen.dart';
import 'transaction_history_screen.dart';

class PiggyDashboardScreen extends StatefulWidget {
  final PiggyDashboardController? controller;
  final PiggyApiService? apiService;
  final AuthService? authService;

  const PiggyDashboardScreen({
    super.key,
    this.controller,
    this.apiService,
    this.authService,
  });

  @override
  State<PiggyDashboardScreen> createState() => _PiggyDashboardScreenState();
}

class _PiggyDashboardScreenState extends State<PiggyDashboardScreen> {
  late final PiggyDashboardController _controller;
  late final bool _ownsController;

  @override
  void initState() {
    super.initState();
    _ownsController = widget.controller == null;
    _controller = widget.controller ??
        PiggyDashboardController(apiService: widget.apiService);
    if (_controller.data == null && !_controller.isLoading) {
      _controller.loadDashboard();
    }
  }

  @override
  void dispose() {
    if (_ownsController) {
      _controller.dispose();
    }
    super.dispose();
  }

  Future<void> _openQuickAdd(String initialType,
      {TransactionModel? existing}) async {
    List<CategoryModel> categories = const [];
    try {
      categories = await _controller.listCategories();
    } catch (_) {}
    if (!mounted) return;
    await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => QuickAddTransactionSheet(
        initialType: initialType,
        existing: existing,
        availableCategories: categories,
        onSubmit: ({
          required title,
          required amount,
          required transactionType,
          required category,
          required transactionDate,
          categoryId,
          subcategoryId,
          subcategory,
          transactionTime,
          paymentMethod,
          notes,
          attachmentBytes,
          attachmentFilename,
        }) {
          if (existing != null) {
            return _controller.editTransaction(
              existing.id,
              title: title,
              amount: amount,
              transactionType: transactionType,
              category: category,
              categoryId: categoryId,
              subcategoryId: subcategoryId,
              subcategory: subcategory,
              transactionDate: transactionDate,
              transactionTime: transactionTime,
              paymentMethod: paymentMethod,
              notes: notes,
              attachmentBytes: attachmentBytes,
              attachmentFilename: attachmentFilename,
            );
          }
          return _controller.addTransaction(
            title: title,
            amount: amount,
            transactionType: transactionType,
            category: category,
            categoryId: categoryId,
            subcategoryId: subcategoryId,
            subcategory: subcategory,
            transactionDate: transactionDate,
            transactionTime: transactionTime,
            paymentMethod: paymentMethod,
            notes: notes,
            attachmentBytes: attachmentBytes,
            attachmentFilename: attachmentFilename,
          );
        },
      ),
    );
  }

  void _openTransactionDetails(TransactionModel tx) {
    showModalBottomSheet<void>(
      context: context,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(PiggySpacing.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(tx.title,
                style: PiggyTypography.heading(PiggyColors.primaryTextOf(ctx),
                    fontSize: 18)),
            const SizedBox(height: PiggySpacing.xs),
            Text(
              '${tx.transactionType} · ${tx.category} · ${PiggyFormatter.formatIsoDate(tx.transactionDate)}',
              style: PiggyTypography.body(PiggyColors.secondaryTextOf(ctx)),
            ),
            const SizedBox(height: PiggySpacing.md),
            Text(
              PiggyFormatter.formatInr(tx.amount),
              style: PiggyTypography.displayAmount(
                  PiggyColors.primaryTextOf(ctx),
                  fontSize: 24),
            ),
            if (tx.notes != null && tx.notes!.isNotEmpty) ...[
              const SizedBox(height: PiggySpacing.sm),
              Text(tx.notes!,
                  style:
                      PiggyTypography.body(PiggyColors.secondaryTextOf(ctx))),
            ],
            const SizedBox(height: PiggySpacing.lg),
            Row(
              children: [
                Expanded(
                  child: PiggyButton(
                    label: 'Edit',
                    icon: Icons.edit_outlined,
                    variant: PiggyButtonVariant.secondary,
                    onPressed: () {
                      Navigator.pop(ctx);
                      _openQuickAdd(tx.transactionType, existing: tx);
                    },
                  ),
                ),
                const SizedBox(width: PiggySpacing.md),
                Expanded(
                  child: PiggyButton(
                    label: 'Delete',
                    icon: Icons.delete_outline_rounded,
                    variant: PiggyButtonVariant.expense,
                    onPressed: () async {
                      Navigator.pop(ctx);
                      await _controller.deleteTransaction(tx.id);
                    },
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  void _openBillDetails(BillModel bill) {
    showModalBottomSheet<void>(
      context: context,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(PiggySpacing.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(bill.name,
                style: PiggyTypography.heading(PiggyColors.primaryTextOf(ctx),
                    fontSize: 18)),
            const SizedBox(height: PiggySpacing.xs),
            Text(
              'Status: ${bill.effectiveStatus} · Due ${PiggyFormatter.formatIsoDate(bill.dueDate)}',
              style: PiggyTypography.body(PiggyColors.secondaryTextOf(ctx)),
            ),
            const SizedBox(height: PiggySpacing.md),
            Text(
              PiggyFormatter.formatInr(bill.amount),
              style: PiggyTypography.displayAmount(
                  PiggyColors.primaryTextOf(ctx),
                  fontSize: 24),
            ),
            const SizedBox(height: PiggySpacing.lg),
            if (bill.effectiveStatus != 'PAID')
              PiggyButton(
                label: 'Mark as Paid',
                icon: Icons.check_circle_outline_rounded,
                variant: PiggyButtonVariant.income,
                expanded: true,
                onPressed: () async {
                  Navigator.pop(ctx);
                  await _controller.markBillPaid(bill.id);
                },
              ),
          ],
        ),
      ),
    );
  }

  void _openGoalDetails(SavingsJarModel jar) {
    showModalBottomSheet<void>(
      context: context,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(PiggySpacing.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(jar.name,
                style: PiggyTypography.heading(PiggyColors.primaryTextOf(ctx),
                    fontSize: 18)),
            const SizedBox(height: PiggySpacing.sm),
            Text(
              '${PiggyFormatter.formatInr(jar.savedAmount)} saved of ${PiggyFormatter.formatInr(jar.targetAmount)} (${PiggyFormatter.formatPercentage(jar.progressPct)})',
              style: PiggyTypography.body(PiggyColors.secondaryTextOf(ctx)),
            ),
            if (jar.estimatedCompletionDate != null) ...[
              const SizedBox(height: PiggySpacing.xs),
              Text(
                'Estimated completion: ${PiggyFormatter.formatIsoDate(jar.estimatedCompletionDate!)}',
                style: PiggyTypography.caption(PiggyColors.information),
              ),
            ],
            const SizedBox(height: PiggySpacing.lg),
            PiggyButton(
              label: 'View All Goals',
              expanded: true,
              variant: PiggyButtonVariant.secondary,
              onPressed: () {
                Navigator.pop(ctx);
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => SavingsGoalsScreen(
                      controller: _controller,
                      apiService: widget.apiService,
                    ),
                  ),
                );
              },
            ),
          ],
        ),
      ),
    );
  }

  void _openNotificationsSheet() {
    final api = widget.apiService ?? PiggyApiService();
    showModalBottomSheet<void>(
      context: context,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(PiggySpacing.lg),
        child: FutureBuilder<List<Map<String, dynamic>>>(
          future: _controller.isLocalMode
              ? Future.value(const <Map<String, dynamic>>[])
              : api.listNotifications(),
          builder: (context, snapshot) {
            return Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Notifications',
                  style: PiggyTypography.heading(PiggyColors.primaryTextOf(ctx),
                      fontSize: 18),
                ),
                const SizedBox(height: PiggySpacing.md),
                if (snapshot.connectionState == ConnectionState.waiting)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: PiggySpacing.lg),
                    child: Center(child: CircularProgressIndicator()),
                  )
                else if (snapshot.hasError)
                  const PiggyEmptyState(
                    icon: Icons.cloud_off_rounded,
                    title: 'Could not load notifications',
                    message: 'Please try again later.',
                  )
                else if ((snapshot.data ?? const []).isEmpty)
                  const PiggyEmptyState(
                    icon: Icons.notifications_none_rounded,
                    title: 'All caught up',
                    message:
                        'Finance alerts from TESS platform notifications will appear here.',
                  )
                else
                  ConstrainedBox(
                    constraints: const BoxConstraints(maxHeight: 320),
                    child: ListView.separated(
                      shrinkWrap: true,
                      itemCount: snapshot.data!.length,
                      separatorBuilder: (_, __) =>
                          const Divider(height: PiggySpacing.md),
                      itemBuilder: (_, i) {
                        final n = snapshot.data![i];
                        return ListTile(
                          contentPadding: EdgeInsets.zero,
                          leading: const Icon(
                              Icons.notifications_active_outlined,
                              color: PiggyColors.coralPink),
                          title: Text(
                            n['title']?.toString() ?? 'Alert',
                            style: PiggyTypography.body(
                                PiggyColors.primaryTextOf(ctx),
                                fontSize: 14,
                                weight: FontWeight.w600),
                          ),
                          subtitle: Text(
                            n['message']?.toString() ?? '',
                            style: PiggyTypography.caption(
                                PiggyColors.secondaryTextOf(ctx),
                                fontSize: 12),
                          ),
                        );
                      },
                    ),
                  ),
              ],
            );
          },
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: AnimatedBuilder(
          animation: _controller,
          builder: (context, _) {
            if (_controller.isLoading && _controller.data == null) {
              return const PiggyLoadingSkeleton();
            }

            if (_controller.errorMessage != null && _controller.data == null) {
              return PiggyErrorState(
                message: _controller.errorMessage!,
                onRetry: () => _controller.loadDashboard(),
              );
            }

            final data = _controller.data;
            if (data == null) {
              return const PiggyLoadingSkeleton();
            }

            return RefreshIndicator(
              color: PiggyColors.coralPink,
              onRefresh: () => _controller.loadDashboard(refresh: true),
              child: ListView(
                padding: const EdgeInsets.all(PiggySpacing.lg),
                children: [
                  DashboardHeader(
                    unreadNotifications: data.notificationsUnreadCount,
                    onNotificationsTap: _openNotificationsSheet,
                    onSettingsTap: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => PiggySettingsScreen(
                          authService: widget.authService,
                          isLocalMode: _controller.isLocalMode,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: PiggySpacing.lg),
                  TotalBalanceCard(
                    balance: data.balance,
                    periodSummary: data.summaries,
                    periodLabel: data.period.label,
                    hideBalance: _controller.hideBalance,
                    onToggleHide: _controller.toggleHideBalance,
                  ),
                  const SizedBox(height: PiggySpacing.lg),
                  FinancialSummaryGrid(
                    summary: data.summaries,
                    hideBalance: _controller.hideBalance,
                    onCardTap: (metric) => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => FinancialBreakdownScreen(
                          metricType: metric,
                          data: data,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: PiggySpacing.lg),
                  IncomeExpenseChartCard(
                    series: data.chartSeries,
                    selectedPeriod: _controller.selectedPeriod,
                    onPeriodChanged: _controller.changePeriod,
                  ),
                  const SizedBox(height: PiggySpacing.lg),
                  SavingsGoalsSection(
                    overview: data.savingsGoals,
                    hideBalance: _controller.hideBalance,
                    onViewAll: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => SavingsGoalsScreen(
                          controller: _controller,
                          apiService: widget.apiService,
                        ),
                      ),
                    ),
                    onCreateGoal: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => SavingsGoalsScreen(
                          controller: _controller,
                          apiService: widget.apiService,
                        ),
                      ),
                    ),
                    onGoalTap: _openGoalDetails,
                  ),
                  const SizedBox(height: PiggySpacing.lg),
                  BudgetOverviewSection(
                    budget: data.budget,
                    hideBalance: _controller.hideBalance,
                    onOpenBudgetPlanner: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) =>
                            BudgetOverviewScreen(controller: _controller),
                      ),
                    ),
                  ),
                  const SizedBox(height: PiggySpacing.lg),
                  UpcomingBillsSection(
                    bills: data.upcomingBills,
                    hideBalance: _controller.hideBalance,
                    onBillTap: _openBillDetails,
                  ),
                  const SizedBox(height: PiggySpacing.lg),
                  RecentTransactionsSection(
                    transactions: data.recentTransactions,
                    hideBalance: _controller.hideBalance,
                    onViewAll: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => TransactionHistoryScreen(
                          controller: _controller,
                          apiService: widget.apiService,
                        ),
                      ),
                    ),
                    onQuickAddIncome: () => _openQuickAdd('INCOME'),
                    onQuickAddExpense: () => _openQuickAdd('EXPENSE'),
                    onTransactionTap: _openTransactionDetails,
                  ),
                  const SizedBox(height: PiggySpacing.lg),
                  FinancialInsightsSection(insights: data.insights),
                  const SizedBox(height: PiggySpacing.xxl),
                ],
              ),
            );
          },
        ),
      ),
    );
  }
}
