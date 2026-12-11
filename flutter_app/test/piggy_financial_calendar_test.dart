import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_calendar_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeCalendarApiService extends PiggyApiService {
  int createReminderCalls = 0;
  int completeReminderCalls = 0;

  @override
  Future<List<CalendarEventModel>> listCalendarEvents({
    required String startDate,
    required String endDate,
    List<String>? eventTypes,
  }) async {
    return const [
      CalendarEventModel(
        eventId: 'evt_1',
        eventType: 'EXPENSE',
        title: 'Groceries',
        eventDate: '2026-12-12',
        amount: '500.00',
        status: 'POSTED',
        sourceEntityType: 'TRANSACTION',
        sourceEntityId: 'tx_1',
        isActual: true,
      ),
      CalendarEventModel(
        eventId: 'evt_2',
        eventType: 'REMINDER',
        title: 'Pay Rent',
        eventDate: '2026-12-12',
        status: 'PENDING',
        sourceEntityType: 'REMINDER',
        sourceEntityId: 'rem_1',
        isActual: false,
      ),
    ];
  }

  @override
  Future<CalendarDaySummaryModel> getCalendarDaySummary(String targetDate) async {
    return CalendarDaySummaryModel(
      targetDate: targetDate,
      actualIncome: '0.00',
      actualExpenses: '500.00',
      netCashFlow: '-500.00',
      incomeCount: 0,
      expenseCount: 1,
      billsDueCount: 0,
      outstandingBillAmount: '0.00',
      events: const [
        CalendarEventModel(
          eventId: 'evt_1',
          eventType: 'EXPENSE',
          title: 'Groceries',
          eventDate: '2026-12-12',
          amount: '500.00',
          status: 'POSTED',
          sourceEntityType: 'TRANSACTION',
          sourceEntityId: 'tx_1',
          isActual: true,
        ),
        CalendarEventModel(
          eventId: 'evt_2',
          eventType: 'REMINDER',
          title: 'Pay Rent',
          eventDate: '2026-12-12',
          status: 'PENDING',
          sourceEntityType: 'REMINDER',
          sourceEntityId: 'rem_1',
          isActual: false,
        ),
      ],
    );
  }

  @override
  Future<void> createReminder({
    required String title,
    String? description,
    required String reminderDate,
    String? reminderTime,
  }) async {
    createReminderCalls += 1;
  }

  @override
  Future<void> completeReminder(String id) async {
    completeReminderCalls += 1;
  }
}

void main() {
  testWidgets('FinancialCalendarScreen renders month grid, day summary, reminder creation and completion', (tester) async {
    final api = _FakeCalendarApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: FinancialCalendarScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Financial Calendar'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Groceries'),
      250,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('Groceries'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Pay Rent'),
      250,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('Pay Rent'), findsOneWidget);

    // Complete reminder
    await tester.tap(find.byTooltip('Complete Reminder'));
    await tester.pumpAndSettle();
    expect(api.completeReminderCalls, 1);

    // Create reminder
    await tester.tap(find.byTooltip('Add Reminder'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextFormField, 'Reminder Title'), 'Check Budget');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();
    expect(api.createReminderCalls, 1);
  });
}
