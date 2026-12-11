import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/transaction_history_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeExpenseApiService extends PiggyApiService {
  int deleteCalls = 0;
  int exportCalls = 0;
  String? lastQuery;
  String? lastType;

  @override
  Future<List<TransactionModel>> listTransactions({
    String? q,
    String? transactionType,
    String? category,
    String? categoryId,
    String? subcategory,
    String? paymentMethod,
    String? startDate,
    String? endDate,
    String sortBy = 'newest',
    int limit = 50,
    int offset = 0,
  }) async {
    lastQuery = q;
    lastType = transactionType;
    final all = [
      const TransactionModel(
        id: 'tx_1',
        title: 'Coffee',
        amount: '250.00',
        transactionType: 'EXPENSE',
        category: 'Food & Dining',
        paymentMethod: 'UPI',
        transactionDate: '2026-12-11',
      ),
      const TransactionModel(
        id: 'tx_2',
        title: 'Salary',
        amount: '90000.00',
        transactionType: 'INCOME',
        category: 'Salary',
        paymentMethod: 'Bank Transfer',
        transactionDate: '2026-12-01',
      ),
    ];
    return all.where((t) {
      if (transactionType != null && t.transactionType != transactionType) return false;
      if (q != null && q.isNotEmpty && !t.title.toLowerCase().contains(q.toLowerCase())) {
        return false;
      }
      return true;
    }).toList();
  }

  @override
  Future<List<CategoryModel>> listCategories({String? transactionType}) async => const [];

  @override
  Future<String> exportTransactionsCsv({
    String? q,
    String? transactionType,
    String? category,
    String? paymentMethod,
    String? startDate,
    String? endDate,
    String sortBy = 'newest',
  }) async {
    exportCalls += 1;
    return 'Transaction Date,Transaction Type,Amount\n2026-12-11,EXPENSE,250.00\n';
  }

  @override
  Future<void> deleteTransaction(String id) async {
    deleteCalls += 1;
  }
}

void main() {
  testWidgets('Activity screen renders date-grouped transactions, filters, exports CSV, and deletes with confirmation', (tester) async {
    final api = _FakeExpenseApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: TransactionHistoryScreen(controller: controller, apiService: api),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Coffee'), findsOneWidget);
    expect(find.text('Salary'), findsOneWidget);

    // Filter by Income
    await tester.tap(find.text('Income'));
    await tester.pumpAndSettle();
    expect(api.lastType, 'INCOME');
    expect(find.text('Salary'), findsOneWidget);
    expect(find.text('Coffee'), findsNothing);

    // Export CSV
    await tester.tap(find.byTooltip('Export CSV'));
    await tester.pumpAndSettle();
    expect(api.exportCalls, 1);

    // Open details & delete with confirmation
    await tester.tap(find.text('Salary'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Delete'));
    await tester.pumpAndSettle();
    expect(find.text('Delete Transaction?'), findsOneWidget);
    await tester.tap(find.widgetWithText(ElevatedButton, 'Delete'));
    await tester.pumpAndSettle();
    expect(api.deleteCalls, 1);
  });
}

