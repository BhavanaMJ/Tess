import 'dart:math';

import 'package:decimal/decimal.dart';
import 'package:sqflite/sqflite.dart';

import '../../features/dashboard/models/dashboard_models.dart';
import '../datasources/local_piggy_data_source.dart';
import 'piggy_database.dart';
import 'piggy_local_calculations.dart';
import 'piggy_local_ledger_repository.dart';

/// Local SQLite repository for Budget Planner (Feature 04).
class PiggyLocalBudgetRepository {
  static const String defaultUserId = PiggyLocalLedgerRepository.defaultUserId;
  static final Random _rand = Random.secure();

  final LocalPiggyDataSource _dataSource;

  PiggyLocalBudgetRepository(this._dataSource);

  Database get _db => _dataSource.db;

  static String _generateId(String prefix) {
    final ts = DateTime.now().microsecondsSinceEpoch.toRadixString(36);
    final r = _rand.nextInt(1 << 30).toRadixString(36);
    return '$prefix-$ts-$r';
  }

  static String _nowIso() => DateTime.now().toUtc().toIso8601String();

  Future<List<BudgetPlanModel>> listBudgetPlans({bool includeArchived = false}) async {
    final where = includeArchived
        ? 'user_id = ?'
        : "user_id = ? AND status != 'ARCHIVED'";
    final rows = await _db.query(
      'piggy_budget_plans',
      where: where,
      whereArgs: [defaultUserId],
      orderBy: 'created_at DESC',
    );

    final allTx = await _db.query(
      'piggy_transactions',
      where: 'user_id = ?',
      whereArgs: [defaultUserId],
    );

    final result = <BudgetPlanModel>[];
    for (final row in rows) {
      result.add(await _hydratePlan(row, allTx));
    }
    return result;
  }

  Future<BudgetPlanModel?> getBudgetPlan(String planId) async {
    final rows = await _db.query(
      'piggy_budget_plans',
      where: 'id = ? AND user_id = ?',
      whereArgs: [planId, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) return null;
    final allTx = await _db.query(
      'piggy_transactions',
      where: 'user_id = ?',
      whereArgs: [defaultUserId],
    );
    return _hydratePlan(rows.first, allTx);
  }

  Future<BudgetPlanModel> createBudgetPlan({
    required String name,
    required String periodType,
    required String startDate,
    required String endDate,
    required String totalLimit,
    int warningThresholdPct = 80,
    List<Map<String, String>> categoryLimits = const [],
  }) async {
    final trimmed = name.trim();
    if (trimmed.isEmpty) throw ArgumentError('Budget name cannot be empty.');
    final limit = Decimal.tryParse(totalLimit.trim());
    if (limit == null || limit <= Decimal.zero) {
      throw ArgumentError('Budget limit must be positive.');
    }
    if (startDate.compareTo(endDate) > 0) {
      throw ArgumentError('start_date cannot be after end_date.');
    }

    final now = _nowIso();
    final planId = _generateId('bplan');

    await _dataSource.runInTransaction((txn) async {
      await txn.insert('piggy_budget_plans', {
        'id': planId,
        'user_id': defaultUserId,
        'name': trimmed,
        'period_type': periodType.trim().toUpperCase(),
        'start_date': startDate,
        'end_date': endDate,
        'overall_limit': PiggyLocalCalculations.formatDecimal2(limit),
        'status': 'ACTIVE',
        'created_at': now,
        'updated_at': now,
      });

      for (final cat in categoryLimits) {
        final catName = (cat['category'] ?? '').trim();
        final catLimit = Decimal.tryParse((cat['limit_amount'] ?? '').trim());
        if (catName.isEmpty || catLimit == null || catLimit <= Decimal.zero) {
          throw ArgumentError('Invalid category limit for "$catName".');
        }
        await txn.insert('piggy_budget_category_limits', {
          'id': _generateId('bcat'),
          'budget_id': planId,
          'user_id': defaultUserId,
          'category': catName,
          'limit_amount': PiggyLocalCalculations.formatDecimal2(catLimit),
          'created_at': now,
          'updated_at': now,
        });
      }
    });

    return (await getBudgetPlan(planId))!;
  }

  Future<BudgetPlanModel> updateBudgetPlan(
    String planId, {
    String? name,
    String? totalLimit,
    String? startDate,
    String? endDate,
    int? warningThresholdPct,
    String? status,
  }) async {
    final existing = await getBudgetPlan(planId);
    if (existing == null) throw StateError('Budget plan not found: $planId');

    final updates = <String, Object?>{'updated_at': _nowIso()};
    if (name != null) {
      final trimmed = name.trim();
      if (trimmed.isEmpty) throw ArgumentError('Budget name cannot be empty.');
      updates['name'] = trimmed;
    }
    if (totalLimit != null) {
      final parsed = Decimal.tryParse(totalLimit.trim());
      if (parsed == null || parsed <= Decimal.zero) {
        throw ArgumentError('Budget limit must be positive.');
      }
      updates['overall_limit'] = PiggyLocalCalculations.formatDecimal2(parsed);
    }
    if (startDate != null) updates['start_date'] = startDate;
    if (endDate != null) updates['end_date'] = endDate;
    if (status != null) updates['status'] = status.trim().toUpperCase();

    await _db.update(
      'piggy_budget_plans',
      updates,
      where: 'id = ? AND user_id = ?',
      whereArgs: [planId, defaultUserId],
    );
    return (await getBudgetPlan(planId))!;
  }

  Future<void> archiveBudgetPlan(String planId) async {
    await updateBudgetPlan(planId, status: 'ARCHIVED');
  }

  Future<BudgetPlanModel> _hydratePlan(
    Map<String, Object?> row,
    List<Map<String, Object?>> allTx,
  ) async {
    final planId = row['id'] as String;
    final startDate = row['start_date'] as String;
    final endDate = row['end_date'] as String;
    final totalLimit = PiggyDatabase.decimalFromStorage(row['overall_limit']);
    const threshold = 80;

    final summary = PiggyLocalCalculations.summarizePeriodTransactions(
      transactions: allTx,
      startDate: startDate,
      endDate: endDate,
    );

    final spent = summary.expenses;
    final remaining = totalLimit - spent;
    final pct = totalLimit > Decimal.zero
        ? ((spent * Decimal.fromInt(100)) / totalLimit)
            .toDecimal(scaleOnInfinitePrecision: 4)
            .round(scale: 2)
        : Decimal.zero;

    final healthStatus = pct >= Decimal.fromInt(100)
        ? 'EXCEEDED'
        : (pct >= Decimal.fromInt(threshold) ? 'WARNING' : 'NORMAL');

    final catRows = await _db.query(
      'piggy_budget_category_limits',
      where: 'budget_id = ? AND user_id = ?',
      whereArgs: [planId, defaultUserId],
    );

    final catJsonList = catRows.map((c) {
      final catName = c['category'] as String;
      final catLimit = PiggyDatabase.decimalFromStorage(c['limit_amount']);
      final catSpent = summary.categoryExpenses[catName] ?? Decimal.zero;
      final catRem = catLimit - catSpent;
      final catPct = catLimit > Decimal.zero
          ? ((catSpent * Decimal.fromInt(100)) / catLimit)
              .toDecimal(scaleOnInfinitePrecision: 4)
              .round(scale: 2)
          : Decimal.zero;
      return {
        'id': c['id'],
        'category_id': c['category_id'],
        'category': catName,
        'original_limit': catLimit.toStringAsFixed(2),
        'effective_limit': catLimit.toStringAsFixed(2),
        'actual_spending': catSpent.toStringAsFixed(2),
        'status': catPct >= Decimal.fromInt(100)
            ? 'EXCEEDED'
            : catPct >= Decimal.fromInt(threshold) ? 'WARNING' : 'NORMAL',
        'remaining_amount': catRem.toStringAsFixed(2),
        'utilization_pct': catPct.toStringAsFixed(2),
      };
    }).toList();

    return BudgetPlanModel.fromJson({
      'id': planId,
      'name': row['name'],
      'period_type': row['period_type'],
      'start_date': startDate,
      'end_date': endDate,
      'total_limit': totalLimit.toStringAsFixed(2),
      'original_limit': totalLimit.toStringAsFixed(2),
      'effective_limit': totalLimit.toStringAsFixed(2),
      'actual_spending': spent.toStringAsFixed(2),
      'spent_amount': spent.toStringAsFixed(2),
      'remaining_amount': remaining.toStringAsFixed(2),
      'utilization_pct': pct.toStringAsFixed(2),
      'warning_threshold_pct': threshold,
      'health_status': healthStatus,
      'status': row['status'],
      'category_summaries': catJsonList,
    });
  }
}
