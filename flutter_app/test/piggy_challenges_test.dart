import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/challenges_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeChallengesApiService extends PiggyApiService {
  bool started = false;
  bool paused = false;

  @override
  Future<List<ChallengeCatalogItemModel>> getChallengesCatalog() async {
    return const [
      ChallengeCatalogItemModel(
        templateKey: 'save_5k_30d',
        title: '₹5,000 in 30 Days',
        description: 'Save ₹5,000 over 30 days.',
        challengeType: 'SAVINGS_TARGET',
        suggestedTargetAmount: '5000.00',
        suggestedDays: 30,
      ),
    ];
  }

  @override
  Future<List<ChallengeModel>> listChallenges() async {
    return [
      ChallengeModel(
        id: 'chal-1',
        title: '₹5,000 in 30 Days',
        challengeType: 'SAVINGS_TARGET',
        targetAmount: '5000.00',
        currentValue: '2500.00',
        remainingValue: '2500.00',
        progressPct: '50.00',
        startDate: '2026-12-01',
        endDate: '2026-12-31',
        daysRemaining: 19,
        status: paused ? 'PAUSED' : 'ACTIVE',
      ),
    ];
  }

  @override
  Future<ChallengeModel> createChallenge({
    String? templateKey,
    required String title,
    String? description,
    required String challengeType,
    required String targetAmount,
    String? category,
    required String startDate,
    required String endDate,
  }) async {
    started = true;
    return (await listChallenges()).first;
  }

  @override
  Future<void> pauseChallenge(String id) async {
    paused = true;
  }
}

void main() {
  testWidgets('ChallengesScreen renders active challenges, catalog, and pauses',
      (tester) async {
    final api = _FakeChallengesApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: ChallengesScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Challenges'), findsOneWidget);
    expect(find.text('₹5,000 in 30 Days'), findsWidgets);

    await tester.tap(find.text('Pause'));
    await tester.pumpAndSettle();
    expect(api.paused, isTrue);

    await tester.tap(find.text('Start'));
    await tester.pumpAndSettle();
    expect(api.started, isTrue);
  });
}

