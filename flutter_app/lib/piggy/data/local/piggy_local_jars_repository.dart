import 'dart:math';

import 'package:decimal/decimal.dart';
import 'package:sqflite/sqflite.dart';

import '../../features/dashboard/models/dashboard_models.dart';
import '../datasources/local_piggy_data_source.dart';
import 'piggy_database.dart';
import 'piggy_local_calculations.dart';
import 'piggy_local_ledger_repository.dart';

/// Local SQLite repository for Interactive Savings Jars (Feature 03).
class PiggyLocalJarsRepository {
  static const String defaultUserId = PiggyLocalLedgerRepository.defaultUserId;
  static final Random _rand = Random.secure();

  final LocalPiggyDataSource _dataSource;

  PiggyLocalJarsRepository(this._dataSource);

  Database get _db => _dataSource.db;

  static String _generateId(String prefix) {
    final ts = DateTime.now().microsecondsSinceEpoch.toRadixString(36);
    final r = _rand.nextInt(1 << 30).toRadixString(36);
    return '$prefix-$ts-$r';
  }

  static String _nowIso() => DateTime.now().toUtc().toIso8601String();
  static String _todayStr() => DateTime.now().toIso8601String().split('T').first;

  Future<List<SavingsJarModel>> listJars() async {
    final rows = await _db.query(
      'piggy_savings_jars',
      where: 'user_id = ?',
      whereArgs: [defaultUserId],
      orderBy: 'created_at DESC',
    );
    return rows.map(_mapJar).toList();
  }

  Future<SavingsJarModel?> getJar(String jarId) async {
    final rows = await _db.query(
      'piggy_savings_jars',
      where: 'id = ? AND user_id = ?',
      whereArgs: [jarId, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) return null;
    return _mapJar(rows.first);
  }

  Future<SavingsJarModel> createJar({
    required String name,
    required String targetAmount,
    String? targetDate,
    String? notes,
    String? colorHex,
    String initialSavedAmount = '0.00',
  }) async {
    final trimmed = name.trim();
    if (trimmed.isEmpty) throw ArgumentError('Jar name cannot be empty.');
    final target = Decimal.tryParse(targetAmount.trim());
    if (target == null || target <= Decimal.zero) {
      throw ArgumentError('Target amount must be positive.');
    }

    final initial = Decimal.tryParse(initialSavedAmount.trim());
    if (initial == null || initial < Decimal.zero || initial != initial.round(scale: 2)) {
      throw ArgumentError('Initial savings must be a non-negative amount with at most two decimal places.');
    }
    final now = _nowIso();
    final id = _generateId('jar');
    final record = <String, Object?>{
      'id': id,
      'user_id': defaultUserId,
      'name': trimmed,
      'target_amount': PiggyLocalCalculations.formatDecimal2(target),
      'saved_amount': PiggyLocalCalculations.formatDecimal2(initial),
      'currency': 'INR',
      'decimal_places': 2,
      'target_date': targetDate,
      'color_hex': colorHex ?? '#A8D8EA',
      'status': 'ACTIVE',
      'created_at': now,
      'updated_at': now,
    };
    await _dataSource.runInTransaction((txn) async {
      await txn.insert('piggy_savings_jars', record);
      if (initial > Decimal.zero) {
        final txId = _generateId('tx');
        final amount = PiggyLocalCalculations.formatDecimal2(initial);
        await txn.insert('piggy_transactions', {
          'id': txId,
          'user_id': defaultUserId,
          'target_account_id': id,
          'transaction_type': 'SAVINGS_ALLOCATION',
          'amount': amount,
          'title': 'Contribution to $trimmed',
          'category': 'Savings',
          'transaction_date': _todayStr(),
          'created_at': now,
          'updated_at': now,
        });
        await txn.insert('piggy_jar_activities', {
          'id': _generateId('jact'),
          'jar_id': id,
          'user_id': defaultUserId,
          'activity_type': 'CONTRIBUTION',
          'amount': amount,
          'linked_transaction_id': txId,
          'created_at': now,
        });
      }
    });
    return _mapJar(record);
  }

  Future<SavingsJarModel> updateJar(
    String jarId, {
    String? name,
    String? targetAmount,
    String? targetDate,
    String? notes,
    String? status,
  }) async {
    final existing = await getJar(jarId);
    if (existing == null) throw StateError('Savings jar not found: $jarId');

    final updates = <String, Object?>{'updated_at': _nowIso()};
    if (name != null) {
      final trimmed = name.trim();
      if (trimmed.isEmpty) throw ArgumentError('Jar name cannot be empty.');
      updates['name'] = trimmed;
    }
    if (targetAmount != null) {
      final parsed = Decimal.tryParse(targetAmount.trim());
      if (parsed == null || parsed <= Decimal.zero) {
        throw ArgumentError('Target amount must be positive.');
      }
      updates['target_amount'] = PiggyLocalCalculations.formatDecimal2(parsed);
    }
    if (targetDate != null) updates['target_date'] = targetDate;
    if (status != null) updates['status'] = status.trim().toUpperCase();

    await _db.update(
      'piggy_savings_jars',
      updates,
      where: 'id = ? AND user_id = ?',
      whereArgs: [jarId, defaultUserId],
    );
    return (await getJar(jarId))!;
  }

  /// Atomically contributes [amount] to [jarId], recording both a
  /// `SAVINGS_ALLOCATION` ledger entry and a `CONTRIBUTION` jar activity.
  Future<SavingsJarModel> contributeToJar(
    String jarId, {
    required String amount,
    String? note,
    String? activityDate,
  }) async {
    final parsed = Decimal.tryParse(amount.trim());
    if (parsed == null || parsed <= Decimal.zero) {
      throw ArgumentError('Contribution amount must be positive.');
    }

    return _dataSource.runInTransaction((txn) async {
      final jarRows = await txn.query(
        'piggy_savings_jars',
        where: 'id = ? AND user_id = ?',
        whereArgs: [jarId, defaultUserId],
        limit: 1,
      );
      if (jarRows.isEmpty) throw StateError('Savings jar not found: $jarId');
      final jar = jarRows.first;
      final currentSaved = PiggyDatabase.decimalFromStorage(jar['saved_amount']);
      final newSaved = currentSaved + parsed;
      final now = _nowIso();
      final dateStr = activityDate ?? _todayStr();
      final txId = _generateId('tx');

      await txn.insert('piggy_transactions', {
        'id': txId,
        'user_id': defaultUserId,
        'account_id': null,
        'target_account_id': jarId,
        'transaction_type': 'SAVINGS_ALLOCATION',
        'amount': PiggyLocalCalculations.formatDecimal2(parsed),
        'currency': 'INR',
        'decimal_places': 2,
        'title': 'Contribution to ${jar['name']}',
        'category': 'Savings',
        'transaction_date': dateStr,
        'notes': note,
        'is_simulated': 0,
        'is_reversed': 0,
        'is_deleted': 0,
        'created_at': now,
        'updated_at': now,
      });

      await txn.insert('piggy_jar_activities', {
        'id': _generateId('jact'),
        'jar_id': jarId,
        'user_id': defaultUserId,
        'activity_type': 'CONTRIBUTION',
        'amount': PiggyLocalCalculations.formatDecimal2(parsed),
        'currency': 'INR',
        'decimal_places': 2,
        'linked_transaction_id': txId,
        'note': note,
        'created_at': now,
      });

      await txn.update(
        'piggy_savings_jars',
        {
          'saved_amount': PiggyLocalCalculations.formatDecimal2(newSaved),
          'updated_at': now,
        },
        where: 'id = ? AND user_id = ?',
        whereArgs: [jarId, defaultUserId],
      );

      final updated = await txn.query(
        'piggy_savings_jars',
        where: 'id = ?',
        whereArgs: [jarId],
        limit: 1,
      );
      return _mapJar(updated.first);
    });
  }

  /// Atomically withdraws [amount] from [jarId], validating available jar balance.
  Future<SavingsJarModel> withdrawFromJar(
    String jarId, {
    required String amount,
    String? note,
    String? activityDate,
  }) async {
    final parsed = Decimal.tryParse(amount.trim());
    if (parsed == null || parsed <= Decimal.zero) {
      throw ArgumentError('Withdrawal amount must be positive.');
    }

    return _dataSource.runInTransaction((txn) async {
      final jarRows = await txn.query(
        'piggy_savings_jars',
        where: 'id = ? AND user_id = ?',
        whereArgs: [jarId, defaultUserId],
        limit: 1,
      );
      if (jarRows.isEmpty) throw StateError('Savings jar not found: $jarId');
      final jar = jarRows.first;
      final currentSaved = PiggyDatabase.decimalFromStorage(jar['saved_amount']);
      if (parsed > currentSaved) {
        throw ArgumentError(
          'Insufficient jar balance. Available: ₹${currentSaved.toStringAsFixed(2)}',
        );
      }

      final newSaved = currentSaved - parsed;
      final now = _nowIso();
      final dateStr = activityDate ?? _todayStr();
      final txId = _generateId('tx');

      await txn.insert('piggy_transactions', {
        'id': txId,
        'user_id': defaultUserId,
        'account_id': jarId,
        'target_account_id': '__AVAILABLE__',
        'transaction_type': 'SAVINGS_ALLOCATION',
        'amount': PiggyLocalCalculations.formatDecimal2(parsed),
        'currency': 'INR',
        'decimal_places': 2,
        'title': 'Withdrawal from ${jar['name']}',
        'category': 'Savings',
        'transaction_date': dateStr,
        'notes': note,
        'is_simulated': 0,
        'is_reversed': 0,
        'is_deleted': 0,
        'created_at': now,
        'updated_at': now,
      });

      await txn.insert('piggy_jar_activities', {
        'id': _generateId('jact'),
        'jar_id': jarId,
        'user_id': defaultUserId,
        'activity_type': 'WITHDRAWAL',
        'amount': PiggyLocalCalculations.formatDecimal2(parsed),
        'currency': 'INR',
        'decimal_places': 2,
        'linked_transaction_id': txId,
        'note': note,
        'created_at': now,
      });

      await txn.update(
        'piggy_savings_jars',
        {
          'saved_amount': PiggyLocalCalculations.formatDecimal2(newSaved),
          'updated_at': now,
        },
        where: 'id = ? AND user_id = ?',
        whereArgs: [jarId, defaultUserId],
      );

      final updated = await txn.query(
        'piggy_savings_jars',
        where: 'id = ?',
        whereArgs: [jarId],
        limit: 1,
      );
      return _mapJar(updated.first);
    });
  }

  Future<List<Map<String, Object?>>> listJarActivities(String jarId) async {
    return _db.query(
      'piggy_jar_activities',
      where: 'jar_id = ? AND user_id = ?',
      whereArgs: [jarId, defaultUserId],
      orderBy: 'created_at DESC',
    );
  }

  Future<List<JarActivityModel>> listJarActivityModels(String jarId) async {
    final rows = await listJarActivities(jarId);
    return rows
        .map(
          (r) => JarActivityModel.fromJson({
            'id': r['id'],
            'jar_id': r['jar_id'],
            'activity_type': r['activity_type'],
            'amount': PiggyDatabase.decimalFromStorage(r['amount']).toStringAsFixed(2),
            'currency': r['currency'] ?? 'INR',
            'note': r['note'],
            'created_at': r['created_at'],
          }),
        )
        .toList();
  }

  Future<JarProgressModel> getJarProgress(String jarId) async {
    final jar = await getJar(jarId);
    if (jar == null) throw StateError('Savings jar not found: $jarId');
    return JarProgressModel.fromJson({
      'jar_id': jar.id,
      'saved_amount': jar.savedAmount,
      'target_amount': jar.targetAmount,
      'remaining_amount': jar.remainingAmount,
      'progress_pct': jar.progressPct,
      'milestones': const [],
    });
  }

  Future<SavingsJarModel> confirmJarPurchase(
    String jarId, {
    required String purchaseAmount,
    String? title,
    String? category,
    String? note,
  }) async {
    final parsed = Decimal.tryParse(purchaseAmount.trim());
    if (parsed == null || parsed <= Decimal.zero) {
      throw ArgumentError('Purchase amount must be positive.');
    }

    return _dataSource.runInTransaction((txn) async {
      final jarRows = await txn.query(
        'piggy_savings_jars',
        where: 'id = ? AND user_id = ?',
        whereArgs: [jarId, defaultUserId],
        limit: 1,
      );
      if (jarRows.isEmpty) throw StateError('Savings jar not found: $jarId');
      final jar = jarRows.first;
      final currentSaved = PiggyDatabase.decimalFromStorage(jar['saved_amount']);
      if (parsed > currentSaved) {
        throw ArgumentError(
          'Insufficient jar balance. Available: ₹${currentSaved.toStringAsFixed(2)}',
        );
      }

      final newSaved = currentSaved - parsed;
      final now = _nowIso();
      final dateStr = _todayStr();
      final txId = _generateId('tx');

      // Jar-funded expense: account_id = jarId so calculateBalances does not double-deduct.
      await txn.insert('piggy_transactions', {
        'id': txId,
        'user_id': defaultUserId,
        'account_id': jarId,
        'target_account_id': null,
        'transaction_type': 'EXPENSE',
        'amount': PiggyLocalCalculations.formatDecimal2(parsed),
        'currency': 'INR',
        'decimal_places': 2,
        'title': title?.trim().isNotEmpty == true ? title!.trim() : 'Purchase from ${jar['name']}',
        'category': category?.trim().isNotEmpty == true ? category!.trim() : 'Shopping',
        'transaction_date': dateStr,
        'notes': note,
        'is_simulated': 0,
        'is_reversed': 0,
        'is_deleted': 0,
        'created_at': now,
        'updated_at': now,
      });

      await txn.insert('piggy_jar_activities', {
        'id': _generateId('jact'),
        'jar_id': jarId,
        'user_id': defaultUserId,
        'activity_type': 'PURCHASE_SPENDING',
        'amount': PiggyLocalCalculations.formatDecimal2(parsed),
        'currency': 'INR',
        'decimal_places': 2,
        'linked_transaction_id': txId,
        'note': note,
        'created_at': now,
      });

      await txn.update(
        'piggy_savings_jars',
        {
          'saved_amount': PiggyLocalCalculations.formatDecimal2(newSaved),
          'updated_at': now,
        },
        where: 'id = ? AND user_id = ?',
        whereArgs: [jarId, defaultUserId],
      );

      final updated = await txn.query(
        'piggy_savings_jars',
        where: 'id = ?',
        whereArgs: [jarId],
        limit: 1,
      );
      return _mapJar(updated.first);
    });
  }

  Future<void> deleteJar(String jarId) async {
    await updateJar(jarId, status: 'ARCHIVED');
  }

  SavingsJarModel _mapJar(Map<String, Object?> r) {
    final target = PiggyDatabase.decimalFromStorage(r['target_amount']);
    final saved = PiggyDatabase.decimalFromStorage(r['saved_amount']);
    final remaining = target > saved ? target - saved : Decimal.zero;
    final pct = target > Decimal.zero
        ? ((saved * Decimal.fromInt(100)) / target)
            .toDecimal(scaleOnInfinitePrecision: 4)
            .round(scale: 2)
        : Decimal.zero;

    return SavingsJarModel.fromJson({
      'id': r['id'],
      'name': r['name'],
      'target_amount': target.toStringAsFixed(2),
      'saved_amount': saved.toStringAsFixed(2),
      'remaining_amount': remaining.toStringAsFixed(2),
      'progress_pct': pct.toStringAsFixed(2),
      'currency': r['currency'] ?? 'INR',
      'target_date': r['target_date'],
      'notes': r['notes'],
      'color_hex': r['color_hex'] ?? '#A8D8EA',
      'status': r['status'] ?? 'ACTIVE',
      'created_at': r['created_at'],
    });
  }
}
