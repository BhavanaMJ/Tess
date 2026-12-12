import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/emergency_fund_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeEmergencyFundApiService extends PiggyApiService {
  @override
  Future<EmergencyFundModel> getEmergencyFund() async {
    return const EmergencyFundModel(
      isConfigured: true,
      name: 'Family Emergency Reserve',
      targetCoverageMonths: 6,
      monthlyEssentialExpenses: '10000.00',
      targetAmount: '60000.00',
      currentBalance: '30000.00',
      remainingAmount: '30000.00',
      progressPct: '50.00',
      coverageMonths: '3.00',
      recommendation: 'Progressing well.',
      recentActivities: [],
    );
  }
}

void main() {
  testWidgets('EmergencyFundScreen renders coverage, balance, and actions',
      (tester) async {
    final api = _FakeEmergencyFundApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: EmergencyFundScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Emergency Fund'), findsOneWidget);
    expect(find.text('Family Emergency Reserve'), findsOneWidget);
    expect(find.text('₹30000.00 / ₹60000.00 (50.00%)'), findsOneWidget);
    expect(find.text('Contribute'), findsOneWidget);
    expect(find.text('Withdraw'), findsOneWidget);
  });
}

