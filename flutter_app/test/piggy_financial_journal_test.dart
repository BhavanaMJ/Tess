import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_journal_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeJournalApiService extends PiggyApiService {
  bool archived = false;

  @override
  Future<List<JournalEntryModel>> listJournalEntries({
    String? search,
    String? entryType,
  }) async {
    if (archived) return const [];
    return const [
      JournalEntryModel(
        id: 'jrn-1',
        title: 'December Savings Win',
        body: 'Avoided impulse shopping this week.',
        entryType: 'SAVINGS_REFLECTION',
        entryDate: '2026-12-12',
        tags: ['Savings'],
        mood: 'Confident',
        isArchived: false,
      ),
    ];
  }

  @override
  Future<void> archiveJournalEntry(String id) async {
    archived = true;
  }
}

void main() {
  testWidgets('FinancialJournalScreen renders entries and archives',
      (tester) async {
    final api = _FakeJournalApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: FinancialJournalScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Financial Journal'), findsOneWidget);
    expect(find.text('December Savings Win'), findsOneWidget);

    await tester.tap(find.byIcon(Icons.archive_outlined));
    await tester.pumpAndSettle();
    expect(api.archived, isTrue);
  });
}

