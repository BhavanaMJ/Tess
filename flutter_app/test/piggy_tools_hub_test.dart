import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/screens/piggy_tools_hub_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

void main() {
  testWidgets('PiggyToolsHubScreen renders all 4 feature groups',
      (tester) async {
    final api = PiggyApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: PiggyToolsHubScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Piggy Tools'), findsOneWidget);
    expect(find.text('Financial Intelligence'), findsWidgets);
    expect(find.text('Planning & Purchasing'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Saving & Motivation'), 200);
    expect(find.text('Saving & Motivation'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Personal Finance Records'), 200);
    expect(find.text('Personal Finance Records'), findsOneWidget);
  });
}

