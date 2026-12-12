import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_intelligence_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeIntelligenceApiService extends PiggyApiService {
  bool dismissed = false;
  bool explained = false;

  @override
  Future<IntelligenceOverviewModel> getIntelligenceOverview() async {
    return IntelligenceOverviewModel(
      periodLabel: '2026-12',
      hasSufficientData: true,
      totalActiveInsights: dismissed ? 0 : 1,
      criticalCount: 0,
      warningCount: dismissed ? 0 : 1,
      positiveCount: 0,
      infoCount: 0,
      insights: dismissed
          ? const []
          : const [
              IntelligenceInsightModel(
                id: 'intel-1',
                insightType: 'UNUSUAL_EXPENSE',
                category: 'UNUSUAL',
                severity: 'WARNING',
                title: 'Unusually large Food & Dining expense',
                description:
                    'Dinner (₹5,000.00) is more than 2.5x your historical average.',
                supportingMetrics: {'amount': '5000.00'},
                recommendation: 'Verify this expense was expected.',
                periodLabel: '2026-12',
                confidence: 'MEDIUM',
                status: 'ACTIVE',
                isRead: false,
              ),
            ],
      lastRefreshedAt: '2026-12-12',
    );
  }

  @override
  Future<void> markIntelligenceInsightRead(String insightId) async {}

  @override
  Future<void> dismissIntelligenceInsight(String insightId) async {
    dismissed = true;
  }

  @override
  Future<AIExplanationModel> explainIntelligenceInsight(
      String insightId) async {
    explained = true;
    return const AIExplanationModel(
      insightId: 'intel-1',
      aiAvailable: false,
      explanation: 'Deterministic summary of your Food & Dining expense.',
      isAiGenerated: false,
    );
  }
}

void main() {
  testWidgets(
      'FinancialIntelligenceScreen renders insights, explains, and dismisses',
      (tester) async {
    final api = _FakeIntelligenceApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: FinancialIntelligenceScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Financial Intelligence'), findsOneWidget);
    expect(find.text('Unusually large Food & Dining expense'), findsOneWidget);

    await tester.tap(find.text('Unusually large Food & Dining expense'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Explain Simply'));
    await tester.pumpAndSettle();
    expect(api.explained, isTrue);

    await tester.tap(find.text('Dismiss'));
    await tester.pumpAndSettle();
    expect(api.dismissed, isTrue);
  });
}

