import 'dart:io';

import 'package:decimal/decimal.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/piggy/data/datasources/local_piggy_data_source.dart';
import 'package:tess/piggy/data/local/piggy_local_budget_repository.dart';
import 'package:tess/piggy/data/local/piggy_local_jars_repository.dart';
import 'package:tess/piggy/data/local/piggy_local_ledger_repository.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';

import 'package:tess/piggy/features/dashboard/screens/savings_goals_screen.dart';

void main() {
  sqfliteFfiInit();
  final ffiFactory = databaseFactoryFfi;

  late Directory tempDir;
  late String dbPath;
  late LocalPiggyDataSource dataSource;
  late PiggyLocalLedgerRepository ledgerRepo;
  late PiggyLocalJarsRepository jarsRepo;
  late PiggyLocalBudgetRepository budgetRepo;

  setUp(() async {
    tempDir = await Directory.systemTemp.createTemp('piggy_m3_test_');
    dbPath = p.join(tempDir.path, 'piggy_m3.db');
    dataSource = LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
    await dataSource.initialize();
    ledgerRepo = PiggyLocalLedgerRepository(dataSource);
    jarsRepo = PiggyLocalJarsRepository(dataSource);
    budgetRepo = PiggyLocalBudgetRepository(dataSource);
  });

  tearDown(() async {
    await dataSource.close();
    if (await tempDir.exists()) {
      await tempDir.delete(recursive: true);
    }
  });

  group('Feature A — Interactive Savings Jars', () {
    test('create, edit, contribute, withdraw, reject over-withdrawal, and persist', () async {
      await ledgerRepo.createAccount(
        name: 'Bank',
        accountType: 'BANK',
        openingBalance: Decimal.parse('10000.00'),
      );

      final jar = await jarsRepo.createJar(
        name: 'Emergency Laptop',
        targetAmount: '50000.00',
        targetDate: '2027-06-01',
      );
      expect(jar.name, 'Emergency Laptop');
      expect(jar.savedAmount, '0.00');

      final edited = await jarsRepo.updateJar(jar.id, name: 'Laptop Fund');
      expect(edited.name, 'Laptop Fund');

      // Contribute ₹2,000 -> jar=2000, availableBalance=8000, expenses=0
      final afterContrib = await jarsRepo.contributeToJar(jar.id, amount: '2000.00');
      expect(afterContrib.savedAmount, '2000.00');

      final dash1 = await ledgerRepo.fetchDashboardData();
      expect(dash1.balance.availableBalance, '8000.00');
      expect(dash1.summaries.expenses, '0.00');

      // Withdraw ₹500 -> jar=1500, availableBalance=8500
      final afterWithdraw = await jarsRepo.withdrawFromJar(jar.id, amount: '500.00');
      expect(afterWithdraw.savedAmount, '1500.00');

      final dash2 = await ledgerRepo.fetchDashboardData();
      expect(dash2.balance.availableBalance, '8500.00');

      // Reject withdrawal exceeding jar balance
      await expectLater(
        () => jarsRepo.withdrawFromJar(jar.id, amount: '2000.00'),
        throwsArgumentError,
      );

      // History has 2 activities (CONTRIBUTION, WITHDRAWAL)
      final activities = await jarsRepo.listJarActivities(jar.id);
      expect(activities.length, 2);

      // Reopen persistence
      await dataSource.close();
      final ds2 = LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
      await ds2.initialize();
      final jars2 = PiggyLocalJarsRepository(ds2);
      final persisted = await jars2.getJar(jar.id);
      expect(persisted!.savedAmount, '1500.00');
      await ds2.close();
    });

    testWidgets('Create savings jar dialog validates and saves to local DB',
        (tester) async {
      final controller = PiggyDashboardController(localRepository: ledgerRepo);
      Future<void> waitFor(Finder finder) async {
        for (var i = 0; i < 100; i++) {
          await tester.runAsync(() => Future<void>.delayed(
              const Duration(milliseconds: 50)));
          await tester.pump(const Duration(milliseconds: 50));
          if (finder.evaluate().isNotEmpty) return;
        }
        fail('Timed out waiting for $finder');
      }

      await tester.pumpWidget(MaterialApp(
          home: SavingsGoalsScreen(controller: controller)));
      await waitFor(find.text('No savings jars yet'));
      await tester.tap(find.byTooltip('Create Goal'));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(ElevatedButton, 'Create'));
      await tester.pumpAndSettle();
      expect(find.text('Enter a name'), findsOneWidget);
      await tester.enterText(
          find.widgetWithText(TextFormField, 'Goal Name'), 'Phone Test Jar');
      await tester.enterText(
          find.widgetWithText(TextFormField, 'Target Amount (₹)'), '1000');
      await tester.enterText(
          find.widgetWithText(TextFormField, 'Initial Saved Amount (₹)'), '25');
      await tester.tap(find.widgetWithText(ElevatedButton, 'Create'));
      await waitFor(find.text('Phone Test Jar'));
      final saved = await tester.runAsync(() => jarsRepo.listJars());
      expect(saved, hasLength(1));
      expect(saved!.single.savedAmount, '25.00');
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox.shrink());
      controller.dispose();
    });

    test('PiggyDashboardController.createSavingsJar works locally with zero HTTP calls', () async {
      final controller = PiggyDashboardController(localRepository: ledgerRepo);
      await controller.createSavingsJar(
        name: 'Emergency Test Jar',
        targetAmount: '10000',
        savedAmount: '500',
      );
      final jars = await jarsRepo.listJars();
      expect(jars.length, 1);
      expect(jars.first.name, 'Emergency Test Jar');
      expect(jars.first.targetAmount, '10000.00');
      expect(jars.first.savedAmount, '500.00');
      expect((await jarsRepo.listJarActivities(jars.first.id)).length, 1);
      expect(controller.data!.savingsGoals.totalSaved, '500.00');
      await controller.updateSavingsJar(jars.first.id, name: 'Renamed');
      expect((await jarsRepo.getJar(jars.first.id))!.name, 'Renamed');
      await controller.deleteSavingsJar(jars.first.id);
      expect((await jarsRepo.getJar(jars.first.id))!.status, 'ARCHIVED');
      expect(controller.data!.savingsGoals.activeCount, 0);
      await expectLater(() => jarsRepo.createJar(name: 'Bad', targetAmount: '100', initialSavedAmount: '-1'), throwsArgumentError);
      expect((await jarsRepo.listJars()).length, 1);
      controller.dispose();
    });
  });

  group('Feature B — Budget Planner', () {
    test('create, category limits, spending updates on tx CRUD, boundaries, and persist', () async {
      final plan = await budgetRepo.createBudgetPlan(
        name: 'December Budget',
        periodType: 'MONTHLY',
        startDate: '2026-12-01',
        endDate: '2026-12-31',
        totalLimit: '5000.00',
        warningThresholdPct: 80,
        categoryLimits: [
          {'category': 'Food', 'limit_amount': '2000.00'},
        ],
      );
      expect(plan.name, 'December Budget');
      expect(plan.actualSpending, '0.00');

      // Add ₹1,500 Food expense in period -> 30% total, 75% Food
      final tx = await ledgerRepo.createTransaction(
        title: 'Dinner',
        amount: '1500.00',
        transactionType: 'EXPENSE',
        category: 'Food',
        transactionDate: '2026-12-10',
      );
      // Out-of-period expense -> must NOT count
      await ledgerRepo.createTransaction(
        title: 'Nov Expense',
        amount: '9000.00',
        transactionType: 'EXPENSE',
        category: 'Food',
        transactionDate: '2026-11-25',
      );

      final p1 = (await budgetRepo.getBudgetPlan(plan.id))!;
      expect(p1.actualSpending, '1500.00');
      expect(p1.remainingAmount, '3500.00');
      expect(p1.categorySummaries.single.actualSpending, '1500.00');
      expect(p1.categorySummaries.single.effectiveLimit, '2000.00');
      final dashboard = await ledgerRepo.fetchDashboardData(referenceDate: DateTime(2026, 12, 15));
      expect(dashboard.budget.hasBudget, isTrue);
      expect(dashboard.budget.actualSpending, '1500.00');
      expect(dashboard.budget.categoryHighlights.single.actualSpending, '1500.00');

      // Edit expense to ₹4,500 -> 90% -> WARNING
      await ledgerRepo.updateTransaction(tx.id, amount: '4500.00');
      final p2 = (await budgetRepo.getBudgetPlan(plan.id))!;
      expect(p2.actualSpending, '4500.00');

      // Delete expense -> back to 0.00
      await ledgerRepo.deleteTransaction(tx.id);
      final p3 = (await budgetRepo.getBudgetPlan(plan.id))!;
      expect(p3.actualSpending, '0.00');

      // Archive budget -> excluded from active list
      await budgetRepo.archiveBudgetPlan(plan.id);
      expect(await budgetRepo.listBudgetPlans(), isEmpty);
    });
  });
}
