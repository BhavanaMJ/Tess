import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_analytics_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeAnalyticsApiService extends PiggyApiService {
  int exportCalls = 0;

  @override
  Future<AnalyticsOverviewModel> getAnalyticsOverview({
    String period = 'this_month',
    String? startDate,
    String? endDate,
  }) async {
    return const AnalyticsOverviewModel(
      startDate: '2026-12-01',
      endDate: '2026-12-31',
      aggregation: 'daily',
      summary: AnalyticsSummaryModel(
        totalIncome: '100000.00',
        totalExpenses: '4000.00',
        netSavings: '96000.00',
        savingsRate: '96.00',
        avgDailyExpenses: '129.03',
        avgTransactionAmount: '4000.00',
        incomeCount: 1,
        expenseCount: 1,
      ),
      categories: [
        AnalyticsCategoryItemModel(
          category: 'Food & Dining',
          amount: '4000.00',
          sharePct: '100.00',
          transactionCount: 1,
        ),
      ],
      topExpenses: [
        TransactionModel(
          id: 'tx_1',
          title: 'Dinner',
          amount: '4000.00',
          transactionType: 'EXPENSE',
          category: 'Food & Dining',
          transactionDate: '2026-12-05',
        ),
      ],
    );
  }

  @override
  Future<String> exportAnalyticsCsv({
    String period = 'this_month',
    String? startDate,
    String? endDate,
  }) async {
    exportCalls += 1;
    return 'Report,Piggy Financial Analytics\n';
  }
}

void main() {
  testWidgets('FinancialAnalyticsScreen renders summary cards, category breakdown, and exports CSV', (tester) async {
    final api = _FakeAnalyticsApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: FinancialAnalyticsScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Financial Analytics'), findsOneWidget);
    expect(find.text('₹1,00,000'), findsOneWidget);
    expect(find.text('96%'), findsOneWidget);
    expect(find.text('Food & Dining'), findsOneWidget);

    await tester.tap(find.byTooltip('Export CSV'));
    await tester.pumpAndSettle();
    expect(api.exportCalls, 1);
  });
}

