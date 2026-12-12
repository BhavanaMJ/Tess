import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_health_score_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeHealthScoreApiService extends PiggyApiService {
  @override
  Future<HealthScoreModel> getHealthScore() async {
    return const HealthScoreModel(
      periodLabel: '2026-12',
      formulaVersion: 'v1.0',
      overallScore: 84,
      band: 'Good',
      isProvisional: false,
      confidenceLevel: 'HIGH',
      dataCoveragePct: 100,
      dimensions: [
        HealthDimensionScoreModel(
          key: 'cash_flow',
          name: 'Cash Flow Health',
          baseWeightPct: 35,
          effectiveWeightPct: 35,
          score: 88,
          available: true,
          reason: 'Positive net cash flow.',
        ),
      ],
      recommendations: ['Keep expenses below 75% of income.'],
      disclaimer: 'Educational financial wellness indicator.',
    );
  }
}

void main() {
  testWidgets('FinancialHealthScoreScreen renders score, band, and dimensions',
      (tester) async {
    final api = _FakeHealthScoreApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: FinancialHealthScoreScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Financial Health Score'), findsOneWidget);
    expect(find.text('84 / 100'), findsOneWidget);
    expect(find.text('Good'), findsOneWidget);
    expect(find.text('Cash Flow Health (35% weight)'), findsOneWidget);
  });
}

