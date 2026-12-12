import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/recurring_transactions_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeRecurringApiService extends PiggyApiService {
  bool approved = false;
  bool skipped = false;

  @override
  Future<List<RecurringScheduleModel>> listRecurringSchedules() async {
    return const [
      RecurringScheduleModel(
        id: 'sch-1',
        title: 'House Rent',
        transactionType: 'EXPENSE',
        amount: '18000.00',
        category: 'Rent',
        frequency: 'MONTHLY',
        startDate: '2026-01-01',
        nextOccurrenceDate: '2026-02-01',
        postingMode: 'REQUIRE_CONFIRMATION',
        status: 'ACTIVE',
      ),
    ];
  }

  @override
  Future<List<RecurringOccurrenceModel>> listRecurringOccurrences({
    String? status,
  }) async {
    if (approved || skipped) {
      return const [];
    }
    return const [
      RecurringOccurrenceModel(
        id: 'occ-1',
        scheduleId: 'sch-1',
        occurrenceDate: '2026-02-01',
        status: 'PENDING_APPROVAL',
        amount: '18000.00',
        scheduleTitle: 'House Rent',
        transactionType: 'EXPENSE',
        category: 'Rent',
      ),
    ];
  }

  @override
  Future<void> approveOccurrence(String occId) async {
    approved = true;
  }

  @override
  Future<void> skipOccurrence(String occId) async {
    skipped = true;
  }

  @override
  Future<void> processDueOccurrences() async {}
}

void main() {
  testWidgets(
      'RecurringTransactionsScreen renders schedules and approves occurrence',
      (tester) async {
    final api = _FakeRecurringApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: RecurringTransactionsScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Recurring Transactions'), findsOneWidget);
    expect(find.text('House Rent'), findsWidgets);

    await tester.tap(find.text('Approve & Post'));
    await tester.pumpAndSettle();

    expect(api.approved, isTrue);
  });

  testWidgets('RecurringTransactionsScreen skips pending occurrence',
      (tester) async {
    final api = _FakeRecurringApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: RecurringTransactionsScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Skip'));
    await tester.pumpAndSettle();

    expect(api.skipped, isTrue);
  });
}
