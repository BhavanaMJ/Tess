import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/piggy_dashboard_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';
import 'package:tess/piggy/theme/piggy_theme_controller.dart';
import 'package:tess/piggy/utils/currency_formatter.dart';

class _TestPiggyApiService extends PiggyApiService {
  PiggyDashboardData responseData;
  int createTxCalls = 0;
  int markPaidCalls = 0;

  _TestPiggyApiService(this.responseData);

  @override
  Future<PiggyDashboardData> fetchDashboard({
    ReportingPeriod period = ReportingPeriod.thisMonth,
  }) async {
    return responseData;
  }

  @override
  Future<TransactionModel> createTransaction({
    required String title,
    required String amount,
    required String transactionType,
    required String category,
    required String transactionDate,
    String? categoryId,
    String? subcategoryId,
    String? subcategory,
    String? transactionTime,
    String? paymentMethod,
    String? notes,
  }) async {
    createTxCalls += 1;
    return TransactionModel(
      id: 'tx_new',
      title: title,
      amount: amount,
      transactionType: transactionType,
      category: category,
      transactionDate: transactionDate,
      paymentMethod: paymentMethod,
    );
  }

  @override
  Future<BillModel> updateBillStatus(String billId, String status) async {
    markPaidCalls += 1;
    return BillModel(
      id: billId,
      name: 'Internet Bill',
      amount: '999.00',
      dueDate: '2026-12-08',
      status: status,
      effectiveStatus: status,
      daysUntilDue: -3,
    );
  }
}

PiggyDashboardData _samplePopulatedData() {
  return const PiggyDashboardData(
    currency: 'INR',
    locale: 'en-IN',
    referenceDate: '2026-12-11',
    period: PeriodInfo(
      key: 'this_month',
      label: 'This Month',
      startDate: '2026-12-01',
      endDate: '2026-12-31',
    ),
    balance: BalanceSummary(
      availableBalance: '168000.00',
      emergencyFundBalance: '50000.00',
      totalIncomeAllTime: '80000.00',
      totalExpenseAllTime: '12000.00',
      openingBalanceTotal: '100000.00',
    ),
    summaries: PeriodFinancialSummary(
      income: '80000.00',
      expenses: '12000.00',
      netSavings: '68000.00',
      savingsRate: '85.00',
      previousPeriodIncome: '75000.00',
      previousPeriodExpenses: '15000.00',
    ),
    chartSeries: [
      MonthlyChartPoint(
        monthKey: '2026-11',
        label: 'Nov 26',
        income: '75000.00',
        expenses: '15000.00',
        netSavings: '60000.00',
      ),
      MonthlyChartPoint(
        monthKey: '2026-12',
        label: 'Dec 26',
        income: '80000.00',
        expenses: '12000.00',
        netSavings: '68000.00',
      ),
    ],
    savingsGoals: SavingsGoalsOverview(
      activeCount: 1,
      totalSaved: '10000.00',
      totalTarget: '40000.00',
      overallProgressPct: '25.00',
      jars: [
        SavingsJarModel(
          id: 'jar_1',
          name: 'Goa Trip',
          targetAmount: '40000.00',
          savedAmount: '10000.00',
          progressPct: '25.00',
          estimatedCompletionDate: '2027-01-11',
          status: 'ACTIVE',
        ),
      ],
    ),
    budget: BudgetOverviewModel(
      hasBudget: true,
      periodMonth: '2026-12',
      overallBudget: '20000.00',
      actualSpending: '12000.00',
      remainingAmount: '8000.00',
      utilizationPct: '60.00',
      warningState: 'NORMAL',
      categoryHighlights: [
        BudgetCategoryHighlight(
          category: 'Groceries',
          actualSpending: '12000.00',
          status: 'UNBUDGETED',
        ),
      ],
    ),
    upcomingBills: [
      BillModel(
        id: 'bill_1',
        name: 'Internet Bill',
        amount: '999.00',
        dueDate: '2026-12-08',
        status: 'SCHEDULED',
        effectiveStatus: 'OVERDUE',
        daysUntilDue: -3,
      ),
    ],
    recentTransactions: [
      TransactionModel(
        id: 'tx_1',
        title: 'Groceries',
        amount: '12000.00',
        transactionType: 'EXPENSE',
        category: 'Groceries',
        paymentMethod: 'UPI',
        transactionDate: '2026-12-05',
      ),
    ],
    insights: [
      FinancialInsightModel(
        id: 'ins_1',
        title: 'Savings rate at 85.00%',
        description: 'You retained ₹68000.00 out of ₹80000.00.',
        severity: 'POSITIVE',
        category: 'SAVINGS',
      ),
    ],
    notificationsUnreadCount: 1,
    categoryBreakdown: {'Groceries': '12000.00'},
  );
}

PiggyDashboardData _sampleEmptyData() {
  return const PiggyDashboardData(
    currency: 'INR',
    locale: 'en-IN',
    referenceDate: '2026-12-11',
    period: PeriodInfo(
      key: 'this_month',
      label: 'This Month',
      startDate: '2026-12-01',
      endDate: '2026-12-31',
    ),
    balance: BalanceSummary(
      availableBalance: '0.00',
      emergencyFundBalance: '0.00',
      totalIncomeAllTime: '0.00',
      totalExpenseAllTime: '0.00',
      openingBalanceTotal: '0.00',
    ),
    summaries: PeriodFinancialSummary(
      income: '0.00',
      expenses: '0.00',
      netSavings: '0.00',
      savingsRate: '0.00',
      previousPeriodIncome: '0.00',
      previousPeriodExpenses: '0.00',
    ),
    chartSeries: [],
    savingsGoals: SavingsGoalsOverview(
      activeCount: 0,
      totalSaved: '0.00',
      totalTarget: '0.00',
      overallProgressPct: '0.00',
      jars: [],
    ),
    budget: BudgetOverviewModel(
      hasBudget: false,
      periodMonth: '2026-12',
      overallBudget: '0.00',
      actualSpending: '0.00',
      remainingAmount: '0.00',
      utilizationPct: '0.00',
      warningState: 'UNSET',
      categoryHighlights: [],
    ),
    upcomingBills: [],
    recentTransactions: [],
    insights: [],
    notificationsUnreadCount: 0,
    categoryBreakdown: {},
  );
}

void main() {
  test('Indian INR number grouping and compact formatting', () {
    expect(PiggyFormatter.formatInr('100000.00'), '₹1,00,000.00');
    expect(PiggyFormatter.formatInr('1234567.50'), '₹12,34,567.50');
    expect(PiggyFormatter.formatInr('-5000.00'), '-₹5,000.00');
    expect(PiggyFormatter.formatCompactInr(150000), '₹1.5L');
    expect(PiggyFormatter.formatCompactInr(25000), '₹25K');
  });

  testWidgets('Piggy dashboard renders all sections, toggles balance, and navigates', (tester) async {
    final api = _TestPiggyApiService(_samplePopulatedData());
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        darkTheme: PiggyTheme.darkTheme,
        home: PiggyDashboardScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Total Available Balance'), findsOneWidget);
    expect(find.text('₹1,68,000.00'), findsOneWidget);
    expect(find.text('Monthly Income'), findsOneWidget);
    expect(find.text('Monthly Expenses'), findsOneWidget);
    expect(find.text('Net Savings'), findsOneWidget);
    expect(find.text('Savings Rate'), findsOneWidget);

    // Toggle hide balance
    await tester.tap(find.text('Hide'));
    await tester.pumpAndSettle();
    expect(find.text('₹ ••••••'), findsOneWidget);

    // Scroll down to verify Savings Goals and Upcoming Bills
    await tester.scrollUntilVisible(find.text('Goa Trip'), 250);
    expect(find.text('Goa Trip'), findsOneWidget);

    await tester.scrollUntilVisible(find.text('Internet Bill'), 250);
    expect(find.text('Internet Bill'), findsOneWidget);
    expect(find.text('OVERDUE'), findsOneWidget);

    // Scroll back to top and navigate to Monthly Income breakdown
    await tester.drag(find.byType(ListView), const Offset(0, 1200));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Monthly Income'));
    await tester.pumpAndSettle();
    expect(find.text('Income Breakdown'), findsOneWidget);

    // Back to dashboard
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('Total Available Balance'), findsOneWidget);
  });

  testWidgets('Piggy dashboard quick-add expense submits to backend service', (tester) async {
    final api = _TestPiggyApiService(_samplePopulatedData());
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: PiggyDashboardScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(find.text('Add Expense'), 200);
    await tester.tap(find.text('Add Expense'));
    await tester.pumpAndSettle();

    expect(find.text('Quick-Add Expense'), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextFormField, 'Title'), 'Coffee');
    await tester.enterText(find.widgetWithText(TextFormField, 'Amount (INR ₹)'), '250');
    await tester.ensureVisible(find.text('Save Transaction'));
    await tester.tap(find.text('Save Transaction'));
    await tester.pumpAndSettle();

    expect(api.createTxCalls, 1);
  });

  testWidgets('Piggy dashboard renders honest empty states in dark mode', (tester) async {
    final api = _TestPiggyApiService(_sampleEmptyData());
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        darkTheme: PiggyTheme.darkTheme,
        themeMode: ThemeMode.dark,
        home: PiggyDashboardScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('₹0.00'), findsWidgets);
    await tester.scrollUntilVisible(find.text('No chart records yet'), 200);
    expect(find.text('No chart records yet'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('No savings jars yet'), 200);
    expect(find.text('No savings jars yet'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Budget Planner not configured'), 200);
    expect(find.text('Budget Planner not configured'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('No upcoming bills'), 200);
    expect(find.text('No upcoming bills'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('No transactions yet'), 200);
    expect(find.text('No transactions yet'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Not enough data for insights'), 200);
    expect(find.text('Not enough data for insights'), findsOneWidget);
  });

  test('PiggyThemeController supports System, Light, and Dark modes', () async {
    final tc = PiggyThemeController.instance;
    await tc.setThemeMode(ThemeMode.dark);
    expect(tc.themeMode, ThemeMode.dark);
    await tc.setThemeMode(ThemeMode.light);
    expect(tc.themeMode, ThemeMode.light);
    await tc.setThemeMode(ThemeMode.system);
    expect(tc.themeMode, ThemeMode.system);
  });
}
