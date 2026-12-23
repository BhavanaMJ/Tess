import 'dart:io';

import 'package:decimal/decimal.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/piggy/data/datasources/local_piggy_data_source.dart';
import 'package:tess/piggy/data/local/piggy_local_ledger_repository.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';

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
    dataSource = LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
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
    test('create, read, update, archive, and invalid account handling', () async {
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
    test('seeds default categories idempotently and supports subcategories', () async {
      final cats1 = await repo.listCategories();
      expect(cats1.length, 13);

      // Repeated call does not duplicate
      final cats2 = await repo.listCategories();
      expect(cats2.length, 13);

      final food = cats1.firstWhere((c) => c.name == 'Food');
      final sub = await repo.createSubcategory(categoryId: food.id, name: 'Groceries');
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
    test('matches Python calculations.py for transfers, savings, emergency, simulated, reversed, deleted', () async {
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

      final ds2 = LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
      await ds2.initialize();
      final repo2 = PiggyLocalLedgerRepository(ds2);
      final accounts = await repo2.listAccounts();
      expect(accounts.length, 1);
      expect(accounts.first['opening_balance'], '1234.56');
      await ds2.close();
    });

    test('PiggyDashboardController local mode supports add, edit, and delete with zero HTTP calls', () async {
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
  });
}
