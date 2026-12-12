import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/what_if_simulator_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeSimulatorApiService extends PiggyApiService {
  bool deleted = false;

  @override
  Future<List<SimulationModel>> listSimulations() async {
    if (deleted) return const [];
    return const [
      SimulationModel(
        id: 'sim-1',
        name: 'Buy Laptop',
        scenarioType: 'PURCHASE_IMPACT',
        durationMonths: 6,
        baselineAvailableBalance: '50000.00',
        projectedFinalBalance: '120000.00',
        projectedTotalSavings: '30000.00',
        calculationVersion: 'sim-v1.0',
      ),
    ];
  }

  @override
  Future<void> deleteSimulation(String id) async {
    deleted = true;
  }
}

void main() {
  testWidgets('WhatIfSimulatorScreen renders scenarios and deletes',
      (tester) async {
    final api = _FakeSimulatorApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: WhatIfSimulatorScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('What-if Simulator'), findsOneWidget);
    expect(find.text('Buy Laptop'), findsOneWidget);
    expect(find.text('HYPOTHETICAL'), findsOneWidget);

    await tester.tap(find.byIcon(Icons.delete_outline));
    await tester.pumpAndSettle();
    expect(api.deleted, isTrue);
  });
}

