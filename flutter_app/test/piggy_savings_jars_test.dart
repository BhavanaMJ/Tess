import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/savings_goals_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';
import 'package:tess/piggy/widgets/interactive_jar_visual.dart';

class _FakeJarsApiService extends PiggyApiService {
  int contributeCalls = 0;
  int withdrawCalls = 0;

  @override
  Future<List<SavingsJarModel>> listSavingsJars() async {
    return const [
      SavingsJarModel(
        id: 'jar_1',
        name: 'Goa Trip',
        targetAmount: '10000.00',
        savedAmount: '5000.00',
        remainingAmount: '5000.00',
        progressPct: '50.00',
        status: 'ACTIVE',
      ),
    ];
  }

  @override
  Future<JarProgressModel> getJarProgress(String jarId) async {
    return const JarProgressModel(
      jarId: 'jar_1',
      savedAmount: '5000.00',
      targetAmount: '10000.00',
      remainingAmount: '5000.00',
      progressPct: '50.00',
      contributionTotal: '5000.00',
      withdrawalTotal: '0.00',
      averageContribution: '5000.00',
      milestones: [
        JarMilestoneModel(percent: 25, reached: true, label: '25% Saved'),
        JarMilestoneModel(percent: 50, reached: true, label: '50% Saved'),
        JarMilestoneModel(percent: 75, reached: false, label: '75% Saved'),
        JarMilestoneModel(percent: 100, reached: false, label: '100% Saved'),
      ],
    );
  }

  @override
  Future<List<JarActivityModel>> listJarActivities(String jarId) async {
    return const [
      JarActivityModel(
        id: 'act_1',
        jarId: 'jar_1',
        activityType: 'CONTRIBUTION',
        amount: '5000.00',
        note: 'Initial',
        createdAt: '2026-12-11T10:00:00Z',
      ),
    ];
  }

  @override
  Future<SavingsJarModel> contributeToJar(
    String jarId, {
    required String amount,
    String? note,
    String? idempotencyKey,
  }) async {
    contributeCalls += 1;
    return const SavingsJarModel(
      id: 'jar_1',
      name: 'Goa Trip',
      targetAmount: '10000.00',
      savedAmount: '6000.00',
      remainingAmount: '4000.00',
      progressPct: '60.00',
      status: 'ACTIVE',
    );
  }
}

void main() {
  testWidgets('SavingsGoalsScreen renders InteractiveJarVisual and navigates to JarDetailsScreen', (tester) async {
    final api = _FakeJarsApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: SavingsGoalsScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byType(InteractiveJarVisual), findsOneWidget);
    expect(find.text('Goa Trip'), findsOneWidget);

    // Tap jar to open JarDetailsScreen
    await tester.tap(find.text('Goa Trip'));
    await tester.pumpAndSettle();

    expect(find.text('Milestones'), findsOneWidget);
    expect(find.text('25% Saved'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('CONTRIBUTION'), 200);
    expect(find.text('Jar Activity History'), findsOneWidget);
    expect(find.text('CONTRIBUTION'), findsOneWidget);

    // Scroll back up to Contribute
    await tester.drag(find.byType(ListView), const Offset(0, 600));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Contribute'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextFormField, 'Amount (INR ₹)'), '1000');
    await tester.tap(find.widgetWithText(ElevatedButton, 'Contribute'));
    await tester.pumpAndSettle();

    expect(api.contributeCalls, 1);
  });
}
