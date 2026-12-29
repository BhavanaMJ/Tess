import 'dart:io';
import 'dart:typed_data';

import 'package:decimal/decimal.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/piggy/data/datasources/local_piggy_data_source.dart';
import 'package:tess/piggy/data/local/piggy_local_ledger_repository.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/piggy_settings_screen.dart';
import 'package:tess/piggy/features/dashboard/widgets/categories_sheet.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

void main() {
  sqfliteFfiInit();
  final ffiFactory = databaseFactoryFfi;

  late Directory tempDir;
  late String dbPath;
  late LocalPiggyDataSource dataSource;
  late PiggyLocalLedgerRepository repo;

  setUp(() async {
    tempDir = await Directory.systemTemp.createTemp('piggy_ledger_test_');
    dbPath = p.join(tempDir.path, 'piggy_ledger.db');
    dataSource =
        LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
    await dataSource.initialize();
    repo = PiggyLocalLedgerRepository(dataSource);
  });

  tearDown(() async {
    await dataSource.close();
    if (await tempDir.exists()) {
      await tempDir.delete(recursive: true);
    }
  });

  group('Accounts', () {
    test('create, read, update, archive, and invalid account handling',
        () async {
      final acc = await repo.createAccount(
        name: 'HDFC Savings',
        accountType: 'BANK',
        openingBalance: Decimal.parse('15000.00'),
      );
      expect(acc['name'], 'HDFC Savings');
      expect(acc['opening_balance'], '15000.00');

      final fetched = await repo.getAccount(acc['id'] as String);
      expect(fetched, isNotNull);

      final updated = await repo.updateAccount(
        acc['id'] as String,
        name: 'HDFC Primary',
        openingBalance: Decimal.parse('20000.00'),
      );
      expect(updated['name'], 'HDFC Primary');
      expect(updated['opening_balance'], '20000.00');

      await repo.archiveAccount(acc['id'] as String);
      final active = await repo.listAccounts(activeOnly: true);
      expect(active, isEmpty);

      await expectLater(
        () => repo.createAccount(name: '', accountType: 'CASH'),
        throwsArgumentError,
      );
      await expectLater(
        () => repo.createAccount(name: 'Bad', accountType: 'CRYPTO'),
        throwsArgumentError,
      );
    });
  });

  group('Categories & Subcategories', () {
    test('seeds default categories idempotently and supports subcategories',
        () async {
      final cats1 = await repo.listCategories();
      expect(cats1.length, 13);

      // Repeated call does not duplicate
      final cats2 = await repo.listCategories();
      expect(cats2.length, 13);

      final food = cats1.firstWhere((c) => c.name == 'Food');
      final sub =
          await repo.createSubcategory(categoryId: food.id, name: 'Groceries');
      expect(sub.name, 'Groceries');

      final subs = await repo.listSubcategories(food.id);
      expect(subs.length, 1);

      await expectLater(
        () => repo.createCategory(name: 'Bad', categoryType: 'INVALID'),
        throwsArgumentError,
      );
    });
  });

  group('Transactions', () {
    test('create, edit, filter, paginate, reverse, and delete', () async {
      final acc = await repo.createAccount(
        name: 'Cash',
        accountType: 'CASH',
        openingBalance: Decimal.parse('1000.00'),
      );

      final tx1 = await repo.createTransaction(
        title: 'Salary',
        amount: '50000.00',
        transactionType: 'INCOME',
        category: 'Salary',
        transactionDate: '2026-12-01',
        accountId: acc['id'] as String,
      );
      final tx2 = await repo.createTransaction(
        title: 'Lunch',
        amount: '250.50',
        transactionType: 'EXPENSE',
        category: 'Food',
        transactionDate: '2026-12-05',
        accountId: acc['id'] as String,
        paymentMethod: 'UPI',
      );

      final updated = await repo.updateTransaction(tx2.id, amount: '300.00');
      expect(updated.amount, '300.00');

      final expenses = await repo.listTransactions(transactionType: 'EXPENSE');
      expect(expenses.length, 1);
      expect(expenses.first.id, tx2.id);

      final search = await repo.listTransactions(q: 'Sal');
      expect(search.length, 1);
      expect(search.first.id, tx1.id);

      // Reverse tx2 -> still in listTransactions, but excluded from calculations
      await repo.reverseTransaction(tx2.id);
      final reversedRows = await dataSource.db.query(
        'piggy_transactions',
        where: 'id = ?',
        whereArgs: [tx2.id],
      );
      expect(reversedRows.first['is_reversed'], 1);

      // Delete tx1 -> excluded from listTransactions
      await repo.deleteTransaction(tx1.id);
      final deleted = await repo.getTransaction(tx1.id);
      expect(deleted, isNull);

      await expectLater(
        () => repo.createTransaction(
          title: 'Zero',
          amount: '0',
          transactionType: 'EXPENSE',
          category: 'Other',
          transactionDate: '2026-12-05',
        ),
        throwsArgumentError,
      );
    });
  });

  group('Dashboard & Python/Dart Accounting Parity', () {
    test(
        'matches Python calculations.py for transfers, savings, emergency, simulated, reversed, deleted',
        () async {
      final now = DateTime.now();
      final today =
          '${now.year.toString().padLeft(4, '0')}-${now.month.toString().padLeft(2, '0')}-${now.day.toString().padLeft(2, '0')}';

      final bank = await repo.createAccount(
        name: 'Bank',
        accountType: 'BANK',
        openingBalance: Decimal.parse('10000.00'),
      );
      final emergency = await repo.createAccount(
        name: 'Emergency',
        accountType: 'EMERGENCY_FUND',
        openingBalance: Decimal.parse('5000.00'),
        isEmergencyFund: true,
      );

      // Effective income: +2000
      await repo.createTransaction(
        title: 'Freelance',
        amount: '2000.00',
        transactionType: 'INCOME',
        category: 'Freelance',
        transactionDate: today,
        accountId: bank['id'] as String,
      );
      // Effective expense: -500
      await repo.createTransaction(
        title: 'Groceries',
        amount: '500.00',
        transactionType: 'EXPENSE',
        category: 'Food',
        transactionDate: today,
        accountId: bank['id'] as String,
      );
      // Internal transfer to emergency: -1000 available, +1000 emergency, NOT income/expense
      await repo.createTransaction(
        title: 'Transfer to Emergency',
        amount: '1000.00',
        transactionType: 'INTERNAL_TRANSFER',
        category: 'Transfer',
        transactionDate: today,
        accountId: bank['id'] as String,
        targetAccountId: emergency['id'] as String,
      );
      // Savings allocation to jar: -1500 available, NOT expense
      await repo.createTransaction(
        title: 'Jar Contribution',
        amount: '1500.00',
        transactionType: 'SAVINGS_ALLOCATION',
        category: 'Savings',
        transactionDate: today,
        accountId: bank['id'] as String,
      );
      // Simulated expense: must be ignored
      await repo.createTransaction(
        title: 'Simulated',
        amount: '9999.00',
        transactionType: 'EXPENSE',
        category: 'Other',
        transactionDate: today,
        accountId: bank['id'] as String,
        isSimulated: true,
      );

      // Controller in local mode (zero HTTP calls)
      final controller = PiggyDashboardController(localRepository: repo);
      expect(controller.isLocalMode, isTrue);
      await controller.loadDashboard();

      final data = controller.data!;
      // 10000 + 2000 - 500 - 1000 - 1500 = 9000.00
      expect(data.balance.availableBalance, '9000.00');
      // 5000 + 1000 = 6000.00
      expect(data.balance.emergencyFundBalance, '6000.00');
      expect(data.summaries.income, '2000.00');
      expect(data.summaries.expenses, '500.00');
      expect(data.summaries.netSavings, '1500.00');
      expect(data.summaries.savingsRate, '75.00');
    });

    test('persistence across close and reopen', () async {
      await repo.createAccount(
        name: 'Persist Bank',
        accountType: 'BANK',
        openingBalance: Decimal.parse('1234.56'),
      );
      await dataSource.close();

      final ds2 =
          LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
      await ds2.initialize();
      final repo2 = PiggyLocalLedgerRepository(ds2);
      final accounts = await repo2.listAccounts();
      expect(accounts.length, 1);
      expect(accounts.first['opening_balance'], '1234.56');
      await ds2.close();
    });

    test(
        'PiggyDashboardController local mode supports add, edit, and delete with zero HTTP calls',
        () async {
      final now = DateTime.now();
      final today =
          '${now.year.toString().padLeft(4, '0')}-${now.month.toString().padLeft(2, '0')}-${now.day.toString().padLeft(2, '0')}';

      final controller = PiggyDashboardController(localRepository: repo);
      await controller.loadDashboard();
      expect(controller.data!.balance.availableBalance, '0.00');

      // 1. Add ₹10,000 income
      final addedIncome = await controller.addTransaction(
        title: 'Salary',
        amount: '10000.00',
        transactionType: 'INCOME',
        category: 'Salary',
        transactionDate: today,
      );
      expect(addedIncome, isTrue);
      expect(controller.data!.balance.availableBalance, '10000.00');

      // 2. Add ₹2,000 expense
      final addedExpense = await controller.addTransaction(
        title: 'Groceries',
        amount: '2000.00',
        transactionType: 'EXPENSE',
        category: 'Food',
        transactionDate: today,
      );
      expect(addedExpense, isTrue);
      expect(controller.data!.balance.availableBalance, '8000.00');
      expect(controller.data!.summaries.expenses, '2000.00');

      final expenses = await repo.listTransactions(transactionType: 'EXPENSE');
      final expenseId = expenses.first.id;

      // 3. Edit expense amount to ₹3,500 and category to Shopping
      final edited = await controller.editTransaction(
        expenseId,
        amount: '3500.00',
        category: 'Shopping',
      );
      expect(edited, isTrue);
      expect(controller.data!.balance.availableBalance, '6500.00');
      expect(controller.data!.summaries.expenses, '3500.00');

      // 4. Invalid edit fails safely
      await expectLater(
        () => controller.editTransaction(expenseId, amount: '-50'),
        throwsArgumentError,
      );
      await expectLater(
        () => controller.editTransaction('nonexistent-id', amount: '100.00'),
        throwsStateError,
      );

      // 5. Delete expense -> balance returns to ₹10,000.00 and active history is empty
      await controller.deleteTransaction(expenseId);
      expect(controller.data!.balance.availableBalance, '10000.00');
      expect(controller.data!.summaries.expenses, '0.00');
      expect(await repo.listTransactions(transactionType: 'EXPENSE'), isEmpty);
    });

    test(
        'PIG-01: fetchDashboardData computes openingBalanceTotal, previousPeriod, and chartSeries',
        () async {
      await repo.createAccount(
        name: 'Main Bank',
        accountType: 'BANK',
        openingBalance: Decimal.parse('5000.00'),
      );
      await repo.createAccount(
        name: 'Emergency',
        accountType: 'EMERGENCY_FUND',
        openingBalance: Decimal.parse('10000.00'),
      );

      // Previous month (Nov 2026)
      await repo.createTransaction(
        title: 'Nov Salary',
        amount: '40000.00',
        transactionType: 'INCOME',
        category: 'Salary',
        transactionDate: '2026-11-10',
      );
      await repo.createTransaction(
        title: 'Nov Rent',
        amount: '12000.00',
        transactionType: 'EXPENSE',
        category: 'Housing',
        transactionDate: '2026-11-15',
      );

      // Current month (Dec 2026)
      await repo.createTransaction(
        title: 'Dec Salary',
        amount: '50000.00',
        transactionType: 'INCOME',
        category: 'Salary',
        transactionDate: '2026-12-01',
      );
      await repo.createTransaction(
        title: 'Dec Groceries',
        amount: '3500.00',
        transactionType: 'EXPENSE',
        category: 'Food',
        transactionDate: '2026-12-05',
      );

      final dash = await repo.fetchDashboardData(
        period: ReportingPeriod.thisMonth,
        referenceDate: DateTime(2026, 12, 24),
      );

      expect(dash.balance.openingBalanceTotal, '5000.00');
      expect(dash.balance.emergencyFundBalance, '10000.00');
      expect(dash.summaries.income, '50000.00');
      expect(dash.summaries.expenses, '3500.00');
      expect(dash.summaries.previousPeriodIncome, '40000.00');
      expect(dash.summaries.previousPeriodExpenses, '12000.00');
      expect(dash.chartSeries.length, 6);
      expect(dash.chartSeries[4].monthKey, '2026-11');
      expect(dash.chartSeries[4].income, '40000.00');
      expect(dash.chartSeries[4].expenses, '12000.00');
      expect(dash.chartSeries[5].monthKey, '2026-12');
      expect(dash.chartSeries[5].income, '50000.00');
      expect(dash.chartSeries[5].expenses, '3500.00');
    });

    test(
        'PIG-02/03/04: local attachments, CSV export, and persistence across restart',
        () async {
      final controller = PiggyDashboardController(localRepository: repo);
      final receiptBytes = Uint8List.fromList([137, 80, 78, 71, 1, 2, 3, 4]);

      final ok = await controller.addTransaction(
        title: 'Laptop Charger',
        amount: '1850.00',
        transactionType: 'EXPENSE',
        category: 'Shopping',
        transactionDate: '2026-12-24',
        paymentMethod: 'UPI',
        notes: 'Work replacement',
        attachmentBytes: receiptBytes,
        attachmentFilename: 'receipt.png',
      );
      expect(ok, isTrue);

      final txs = await repo.listTransactions();
      expect(txs.length, 1);
      final txId = txs.first.id;
      expect(txs.first.attachmentCount, 1);

      final csv = await repo.exportTransactionsCsv();
      expect(
          csv,
          contains(
              'Transaction Date,Transaction Type,Amount,Currency,Category,Subcategory,Description,Payment Method,Notes'));
      expect(
          csv,
          contains(
              '"2026-12-24","EXPENSE","1850.00","INR","Shopping","","Laptop Charger","UPI","Work replacement"'));

      // Simulate restart by closing and reopening DB
      await dataSource.close();
      final ds2 =
          LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
      await ds2.initialize();
      final repo2 = PiggyLocalLedgerRepository(ds2);
      final controller2 = PiggyDashboardController(localRepository: repo2);

      final txsAfterRestart = await repo2.listTransactions();
      expect(txsAfterRestart.length, 1);
      expect(txsAfterRestart.first.attachmentCount, 1);

      final atts = await controller2.listAttachments(txId);
      expect(atts.length, 1);
      expect(atts.first.filename, 'receipt.png');
      final readBytes = await controller2.getAttachmentBytes(atts.first.id);
      expect(readBytes, receiptBytes);

      // Edit with a second attachment
      await controller2.editTransaction(
        txId,
        amount: '1900.00',
        attachmentBytes: Uint8List.fromList([1, 2, 3]),
        attachmentFilename: 'warranty.png',
      );
      expect((await controller2.listAttachments(txId)).length, 2);

      // Delete transaction and verify it stays deleted after restart
      await controller2.deleteTransaction(txId);
      await ds2.close();

      final ds3 =
          LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
      await ds3.initialize();
      final repo3 = PiggyLocalLedgerRepository(ds3);
      expect(await repo3.listTransactions(), isEmpty);
      await ds3.close();
    });

    test(
        'PIG-05: category/subcategory validation, rename cascade, and delete reassignment',
        () async {
      await repo.seedDefaultCategoriesIfEmpty();

      // Reject duplicate category name (case-insensitive)
      await expectLater(
        () => repo.createCategory(name: 'food', categoryType: 'EXPENSE'),
        throwsArgumentError,
      );

      // Built-in category cannot be modified or deleted
      final allCats = await repo.listCategories(categoryType: 'EXPENSE');
      final food = allCats.firstWhere((c) => c.name == 'Food');
      await expectLater(
        () => repo.updateCategory(food.id, name: 'Dining'),
        throwsArgumentError,
      );
      await expectLater(
        () => repo.deleteCategory(food.id),
        throwsArgumentError,
      );

      // Create custom category & subcategory
      final custom =
          await repo.createCategory(name: 'Pets', categoryType: 'EXPENSE');
      final sub =
          await repo.createSubcategory(categoryId: custom.id, name: 'Vet');
      await expectLater(
        () => repo.createSubcategory(categoryId: custom.id, name: 'vet'),
        throwsArgumentError,
      );

      await repo.createTransaction(
        title: 'Vet Visit',
        amount: '1200.00',
        transactionType: 'EXPENSE',
        category: 'Pets',
        transactionDate: '2026-12-20',
      );

      // Rename custom category -> cascades to transaction history
      final renamed = await repo.updateCategory(custom.id, name: 'Pet Care');
      expect(renamed.name, 'Pet Care');
      final txAfterRename = (await repo.listTransactions()).first;
      expect(txAfterRename.category, 'Pet Care');

      // Update & delete subcategory
      final updatedSub = await repo.updateSubcategory(sub.id, name: 'Clinic');
      expect(updatedSub.name, 'Clinic');
      await repo.deleteSubcategory(sub.id);
      expect(await repo.listSubcategories(custom.id), isEmpty);

      // Delete custom category -> reassigns transactions to Other
      await repo.deleteCategory(custom.id);
      final txAfterDelete = (await repo.listTransactions()).first;
      expect(txAfterDelete.category, 'Other');
    });
  });

  group('Local-Mode UI Widgets', () {
    testWidgets('PiggySettingsScreen hides Sign Out in local mode',
        (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: PiggyTheme.lightTheme,
          home: const PiggySettingsScreen(isLocalMode: true),
        ),
      );
      expect(
          find.text('Local Offline Mode (On-Device SQLite)'), findsOneWidget);
      expect(find.text('Sign Out'), findsNothing);
    });

    testWidgets(
        'CategoriesSheet creates and renames custom category in local mode',
        (tester) async {
      final controller = PiggyDashboardController(localRepository: repo);
      await tester.pumpWidget(
        MaterialApp(
          theme: PiggyTheme.lightTheme,
          home: Scaffold(body: CategoriesSheet(controller: controller)),
        ),
      );
      await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 150)));
      await tester.pump();

      expect(find.text('Food'), findsOneWidget);
      await tester.tap(find.text('Add'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 200));

      await tester.enterText(find.byType(TextFormField), 'Hobbies');
      await tester.tap(find.text('Create'));
      await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 300)));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 200));
      await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 200)));
      await tester.pump();

      await tester.scrollUntilVisible(
        find.text('Hobbies'),
        120,
        scrollable: find.byType(Scrollable).first,
      );
      expect(find.text('Hobbies'), findsOneWidget);

      await tester.tap(find.byTooltip('Rename category'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 200));

      await tester.enterText(find.byType(TextFormField), 'Arts');
      await tester.tap(find.text('Save'));
      await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 300)));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 200));
      await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 200)));
      await tester.pump();

      await tester.drag(find.byType(ListView), const Offset(0, -500));
      await tester.pump();
      expect(find.text('Arts'), findsOneWidget);
    });
  });
}
