import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/affordability_checker_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeAffordabilityApiService extends PiggyApiService {
  @override
  Future<AffordabilityAssessmentModel> assessPurchaseAffordability({
    required String purchaseName,
    required String purchasePrice,
    String recurringMonthlyCost = '0.00',
    int installmentMonths = 1,
  }) async {
    return const AffordabilityAssessmentModel(
      wishlistItemId: 'adhoc',
      estimatedPrice: '10000.00',
      availableBalance: '25000.00',
      linkedJarBalance: '0.00',
      upcomingBillsTotal: '5000.00',
      pendingRecurringTotal: '0.00',
      remainingProjectedBalance: '10000.00',
      outcome: 'COMFORTABLE',
      explanation: 'You would have ₹10,000.00 remaining.',
      limitations: 'Read-only advisory estimate.',
    );
  }
}

void main() {
  testWidgets('AffordabilityCheckerScreen assesses purchase and renders result',
      (tester) async {
    final api = _FakeAffordabilityApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: AffordabilityCheckerScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.enterText(
        find.widgetWithText(TextFormField, 'Purchase Name'), 'Chair');
    await tester.enterText(
        find.widgetWithText(TextFormField, 'Purchase Price (₹)'), '10000');
    await tester.tap(find.text('Check Affordability'));
    await tester.pumpAndSettle();

    expect(find.text('COMFORTABLE'), findsOneWidget);
    expect(find.text('You would have ₹10,000.00 remaining.'), findsOneWidget);
  });
}

