import 'dart:io';

import 'package:decimal/decimal.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/piggy/data/datasources/local_piggy_data_source.dart';
import 'package:tess/piggy/data/local/piggy_database.dart';
import 'package:tess/piggy/data/local/piggy_database_schema.dart';

void main() {
  sqfliteFfiInit();
  final ffiFactory = databaseFactoryFfi;

  late Directory tempDir;
  late String dbPath;

  const expectedTables = <String>[
    'piggy_accounts',
    'piggy_bills',
    'piggy_budget_alerts',
    'piggy_budget_category_limits',
    'piggy_budget_history',
    'piggy_budget_plans',
    'piggy_budgets',
    'piggy_categories',
    'piggy_challenge_milestones',
    'piggy_challenges',
    'piggy_emergency_fund_activities',
    'piggy_emergency_funds',
    'piggy_financial_health_snapshots',
    'piggy_intelligence_insights',
    'piggy_jar_activities',
    'piggy_journal_entries',
    'piggy_purchase_plans',
    'piggy_recurring_occurrences',
    'piggy_recurring_schedules',
    'piggy_reminders',
    'piggy_savings_jars',
    'piggy_savings_streak_milestones',
    'piggy_savings_streaks',
    'piggy_simulations',
    'piggy_subcategories',
    'piggy_transaction_attachments',
    'piggy_transactions',
    'piggy_wishlist_items',
  ];

  setUp(() async {
    tempDir = await Directory.systemTemp.createTemp('piggy_db_test_');
    dbPath = p.join(tempDir.path, 'piggy_test.db');
  });

  tearDown(() async {
    if (await tempDir.exists()) {
      await tempDir.delete(recursive: true);
    }
  });

  test('1 & 2 & 3. Fresh database creation, version, and all expected tables', () async {
    final ds = LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
    await ds.initialize();
    expect(ds.isReady, isTrue);
    expect(ds.sourceName, 'local_sqlite');

    final version = await ds.db.getVersion();
    expect(version, PiggyDatabaseSchema.currentVersion);
    expect(version, 14);

    final tables = await ds.listTables();
    for (final table in expectedTables) {
      expect(tables, contains(table), reason: 'Missing table: $table');
    }
    await ds.close();
    expect(ds.isReady, isFalse);
  });

  test('4. Foreign key enforcement is enabled and blocks orphan child rows', () async {
    final piggyDb = PiggyDatabase();
    final db = await piggyDb.open(overridePath: dbPath, factory: ffiFactory);

    final fkResult = await db.rawQuery('PRAGMA foreign_keys;');
    expect(fkResult.first['foreign_keys'], 1);

    await expectLater(
      () => db.insert('piggy_subcategories', {
        'id': 'sub-1',
        'category_id': 'nonexistent-cat',
        'user_id': 'local-user',
        'name': 'Coffee',
        'created_at': '2026-12-12T00:00:00Z',
        'updated_at': '2026-12-12T00:00:00Z',
      }),
      throwsA(isA<DatabaseException>()),
    );
    await piggyDb.close();
  });

  test('5. Unique index constraint blocks duplicate budget period/category', () async {
    final piggyDb = PiggyDatabase();
    final db = await piggyDb.open(overridePath: dbPath, factory: ffiFactory);

    await db.insert('piggy_budgets', {
      'id': 'b-1',
      'user_id': 'local-user',
      'period_month': '2026-12',
      'category': 'Food',
      'budget_amount': '5000.00',
      'created_at': '2026-12-12T00:00:00Z',
      'updated_at': '2026-12-12T00:00:00Z',
    });

    await expectLater(
      () => db.insert('piggy_budgets', {
        'id': 'b-2',
        'user_id': 'local-user',
        'period_month': '2026-12',
        'category': 'Food',
        'budget_amount': '6000.00',
        'created_at': '2026-12-12T00:00:00Z',
        'updated_at': '2026-12-12T00:00:00Z',
      }),
      throwsA(isA<DatabaseException>()),
    );
    await piggyDb.close();
  });

  test('6. Database close and reopen preserves persisted data', () async {
    final piggyDb = PiggyDatabase();
    final db1 = await piggyDb.open(overridePath: dbPath, factory: ffiFactory);
    await db1.insert('piggy_accounts', {
      'id': 'acc-1',
      'user_id': 'local-user',
      'name': 'Primary Wallet',
      'account_type': 'CASH',
      'opening_balance': '1000.00',
      'created_at': '2026-12-12T00:00:00Z',
      'updated_at': '2026-12-12T00:00:00Z',
    });
    await piggyDb.close();

    final piggyDb2 = PiggyDatabase();
    final db2 = await piggyDb2.open(overridePath: dbPath, factory: ffiFactory);
    final rows = await db2.query('piggy_accounts', where: 'id = ?', whereArgs: ['acc-1']);
    expect(rows.length, 1);
    expect(rows.first['name'], 'Primary Wallet');
    await piggyDb2.close();
  });

  test('7. Migration from version 1 to currentVersion preserves data and adds all tables', () async {
    final v1Db = PiggyDatabase();
    final dbV1 = await v1Db.open(overridePath: dbPath, factory: ffiFactory, targetVersion: 1);
    expect(await dbV1.getVersion(), 1);

    await dbV1.insert('piggy_accounts', {
      'id': 'acc-v1',
      'user_id': 'local-user',
      'name': 'V1 Account',
      'account_type': 'BANK',
      'opening_balance': '2500.50',
      'created_at': '2026-12-12T00:00:00Z',
      'updated_at': '2026-12-12T00:00:00Z',
    });
    await v1Db.close();

    final upgradedDs = LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
    await upgradedDs.initialize();
    expect(await upgradedDs.db.getVersion(), PiggyDatabaseSchema.currentVersion);

    final tables = await upgradedDs.listTables();
    for (final table in expectedTables) {
      expect(tables, contains(table));
    }

    final rows = await upgradedDs.db.query('piggy_accounts', where: 'id = ?', whereArgs: ['acc-v1']);
    expect(rows.length, 1);
    expect(rows.first['opening_balance'], '2500.50');
    await upgradedDs.close();
  });

  test('8. Transaction rollback after a failed operation', () async {
    final piggyDb = PiggyDatabase();
    final db = await piggyDb.open(overridePath: dbPath, factory: ffiFactory);

    await expectLater(
      () => piggyDb.runInTransaction((txn) async {
        await txn.insert('piggy_accounts', {
          'id': 'acc-tx-1',
          'user_id': 'local-user',
          'name': 'Rollback Test',
          'account_type': 'CASH',
          'opening_balance': '500.00',
          'created_at': '2026-12-12T00:00:00Z',
          'updated_at': '2026-12-12T00:00:00Z',
        });
        throw StateError('Simulated failure');
      }),
      throwsStateError,
    );

    final rows = await db.query('piggy_accounts', where: 'id = ?', whereArgs: ['acc-tx-1']);
    expect(rows, isEmpty);
    await piggyDb.close();
  });

  test('9. Decimal-safe monetary persistence and retrieval', () async {
    final piggyDb = PiggyDatabase();
    final db = await piggyDb.open(overridePath: dbPath, factory: ffiFactory);

    final a = Decimal.parse('0.10');
    final b = Decimal.parse('0.20');
    final exactSum = a + b;
    final largeAmount = Decimal.parse('9876543210.99');

    await db.insert('piggy_accounts', {
      'id': 'acc-dec',
      'user_id': 'local-user',
      'name': 'Decimal Account',
      'account_type': 'BANK',
      'opening_balance': PiggyDatabase.decimalToStorage(largeAmount),
      'created_at': '2026-12-12T00:00:00Z',
      'updated_at': '2026-12-12T00:00:00Z',
    });

    final rows = await db.query('piggy_accounts', where: 'id = ?', whereArgs: ['acc-dec']);
    final restored = PiggyDatabase.decimalFromStorage(rows.first['opening_balance']);
    expect(restored, largeAmount);
    expect(exactSum, Decimal.parse('0.30'));
    await piggyDb.close();
  });

  test('10. Repeated initialization is idempotent and non-destructive', () async {
    final ds = LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
    await ds.initialize();
    await ds.db.insert('piggy_accounts', {
      'id': 'acc-idem',
      'user_id': 'local-user',
      'name': 'Idempotent Account',
      'account_type': 'CASH',
      'opening_balance': '100.00',
      'created_at': '2026-12-12T00:00:00Z',
      'updated_at': '2026-12-12T00:00:00Z',
    });

    // Repeated initialize on open instance
    await ds.initialize();
    await ds.close();

    // Re-initialize on existing file
    final ds2 = LocalPiggyDataSource(overridePath: dbPath, factory: ffiFactory);
    await ds2.initialize();
    final rows = await ds2.db.query('piggy_accounts', where: 'id = ?', whereArgs: ['acc-idem']);
    expect(rows.length, 1);
    await ds2.close();
  });
}
