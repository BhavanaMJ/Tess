import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/budget_overview_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeBudgetApiService extends PiggyApiService {
  List<BudgetPlanModel> plans;
  int createCalls = 0;

  _FakeBudgetApiService(this.plans);

  @override
  Future<List<BudgetPlanModel>> listBudgetPlans() async => plans;

  @override
  Future<BudgetPlanModel> createBudgetPlan({
    required String name,
    String budgetType = 'COMBINED',
    String periodType = 'MONTHLY',
    required String startDate,
    required String endDate,
    required String overallLimit,
    String rolloverPolicy = 'NONE',
    List<Map<String, dynamic>> categoryLimits = const [],
  }) async {
    createCalls += 1;
    final created = BudgetPlanModel(
      id: 'bp_new',
      name: name,
      budgetType: budgetType,
      periodType: periodType,
      startDate: startDate,
      endDate: endDate,
      originalLimit: overallLimit,
      rolloverPolicy: rolloverPolicy,
      rolloverAmount: '0.00',
      effectiveLimit: overallLimit,
      actualSpending: '0.00',
      remainingAmount: overallLimit,
      utilizationPct: '0.00',
      transactionCount: 0,
      avgDailySpending: '0.00',
      remainingDays: 20,
      recommendedDailyAllowance: '500.00',
      projectedEndSpending: '0.00',
      previousPeriodSpending: '0.00',
      status: 'HEALTHY',
    );
    plans = [created];
    return created;
  }
}

void main() {
  testWidgets('BudgetOverviewScreen renders empty state and creates a budget plan', (tester) async {
    final api = _FakeBudgetApiService([]);
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: BudgetOverviewScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('No budget plans yet'), findsOneWidget);
    await tester.tap(find.text('Create Budget'));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Overall Monthly Limit (₹)'),
      '20000',
    );
    await tester.tap(find.text('Create'));
    await tester.pumpAndSettle();

    expect(api.createCalls, 1);
    expect(find.text('Monthly Budget'), findsOneWidget);
    expect(find.text('HEALTHY'), findsOneWidget);
  });

  testWidgets('BudgetOverviewScreen renders category budgets and alerts', (tester) async {
    final api = _FakeBudgetApiService([
      const BudgetPlanModel(
        id: 'bp_1',
        name: 'December Plan',
        budgetType: 'COMBINED',
        periodType: 'MONTHLY',
        startDate: '2026-12-01',
        endDate: '2026-12-31',
        originalLimit: '10000.00',
        rolloverPolicy: 'NONE',
        rolloverAmount: '0.00',
        effectiveLimit: '10000.00',
        actualSpending: '8000.00',
        remainingAmount: '2000.00',
        utilizationPct: '80.00',
        transactionCount: 5,
        avgDailySpending: '727.27',
        remainingDays: 20,
        recommendedDailyAllowance: '100.00',
        projectedEndSpending: '22545.37',
        previousPeriodSpending: '7000.00',
        status: 'APPROACHING',
        categorySummaries: [
          BudgetCategorySummaryModel(
            category: 'Food & Dining',
            originalLimit: '4000.00',
            effectiveLimit: '4000.00',
            actualSpending: '3600.00',
            remainingAmount: '400.00',
            utilizationPct: '90.00',
            status: 'NEAR_LIMIT',
          ),
        ],
        alerts: [
          BudgetAlertModel(
            id: 'a1',
            category: 'Food & Dining',
            thresholdPct: 90,
            message: "Category 'Food & Dining' reached 90% (90.00% used).",
            createdAt: '2026-12-11T10:00:00Z',
          ),
        ],
      ),
    ]);
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: BudgetOverviewScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('December Plan'), findsOneWidget);
    expect(find.text('APPROACHING'), findsOneWidget);
    expect(find.text('Food & Dining'), findsOneWidget);
    expect(find.text('Budget Alerts'), findsOneWidget);
  });
}

