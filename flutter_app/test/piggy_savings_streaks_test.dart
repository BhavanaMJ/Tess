import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/savings_streaks_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeStreaksApiService extends PiggyApiService {
  bool paused = false;

  @override
  Future<List<StreakModel>> listStreaks() async {
    return [
      StreakModel(
        id: 'strk-1',
        name: 'Weekly ₹500 Saver',
        cadence: 'WEEKLY',
        minAmount: '500.00',
        startDate: '2026-12-01',
        status: paused ? 'PAUSED' : 'ACTIVE',
        currentStreak: 3,
        longestStreak: 5,
        currentPeriodAmount: '200.00',
        currentPeriodRemaining: '300.00',
        nextDeadline: '2026-12-14',
      ),
    ];
  }

  @override
  Future<void> pauseStreak(String id) async {
    paused = true;
  }
}

void main() {
  testWidgets('SavingsStreaksScreen renders streaks and pauses',
      (tester) async {
    final api = _FakeStreaksApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: SavingsStreaksScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Savings Streaks'), findsOneWidget);
    expect(find.text('Weekly ₹500 Saver'), findsOneWidget);
    expect(find.text('3 🔥'), findsOneWidget);

    await tester.tap(find.text('Pause'));
    await tester.pumpAndSettle();
    expect(api.paused, isTrue);
  });
}

