import 'dart:math';

import 'package:decimal/decimal.dart';
import 'package:sqflite/sqflite.dart';

import '../../features/dashboard/models/dashboard_models.dart';
import '../datasources/local_piggy_data_source.dart';
import 'piggy_database.dart';
import 'piggy_local_calculations.dart';

/// Local SQLite repository for Piggy's Core Ledger & Dashboard:
/// Accounts, Categories/Subcategories, Transactions, and Dashboard Aggregation.
class PiggyLocalLedgerRepository {
  static const String defaultUserId = 'local-user';
  static final Random _rand = Random.secure();

  final LocalPiggyDataSource _dataSource;

  PiggyLocalLedgerRepository(this._dataSource);

  LocalPiggyDataSource get dataSource => _dataSource;

  Database get _db => _dataSource.db;

  static String _generateId(String prefix) {
    final ts = DateTime.now().microsecondsSinceEpoch.toRadixString(36);
    final r = _rand.nextInt(1 << 30).toRadixString(36);
    return '$prefix-$ts-$r';
  }

  static String _nowIso() => DateTime.now().toUtc().toIso8601String();

  // ---------------------------------------------------------------------------
  // ACCOUNTS
  // ---------------------------------------------------------------------------

  Future<List<Map<String, Object?>>> listAccounts({bool activeOnly = true}) async {
    final where = activeOnly ? 'user_id = ? AND is_active = 1' : 'user_id = ?';
    return _db.query(
      'piggy_accounts',
      where: where,
      whereArgs: [defaultUserId],
      orderBy: 'created_at ASC',
    );
  }

  Future<Map<String, Object?>?> getAccount(String id) async {
    final rows = await _db.query(
      'piggy_accounts',
      where: 'id = ? AND user_id = ?',
      whereArgs: [id, defaultUserId],
      limit: 1,
    );
    return rows.isEmpty ? null : rows.first;
  }

  Future<Map<String, Object?>> createAccount({
    required String name,
    required String accountType,
    Decimal? openingBalance,
    bool isEmergencyFund = false,
  }) async {
    final trimmedName = name.trim();
    if (trimmedName.isEmpty) {
      throw ArgumentError('Account name cannot be empty.');
    }
    final normalizedType = accountType.trim().toUpperCase();
    const allowedTypes = {'CASH', 'BANK', 'UPI', 'SAVINGS', 'EMERGENCY_FUND'};
    if (!allowedTypes.contains(normalizedType)) {
      throw ArgumentError('Unsupported account_type: $accountType');
    }

    final now = _nowIso();
    final id = _generateId('acc');
    final record = <String, Object?>{
      'id': id,
      'user_id': defaultUserId,
      'name': trimmedName,
      'account_type': normalizedType,
      'opening_balance': PiggyLocalCalculations.formatDecimal2(openingBalance ?? Decimal.zero),
      'currency': 'INR',
      'decimal_places': 2,
      'is_emergency_fund': (isEmergencyFund || normalizedType == 'EMERGENCY_FUND') ? 1 : 0,
      'is_active': 1,
      'created_at': now,
      'updated_at': now,
    };
    await _db.insert('piggy_accounts', record);
    return record;
  }

  Future<Map<String, Object?>> updateAccount(
    String id, {
    String? name,
    String? accountType,
    Decimal? openingBalance,
    bool? isEmergencyFund,
  }) async {
    final existing = await getAccount(id);
    if (existing == null) {
      throw StateError('Account not found: $id');
    }

    final updates = <String, Object?>{'updated_at': _nowIso()};
    if (name != null) {
      final trimmed = name.trim();
      if (trimmed.isEmpty) throw ArgumentError('Account name cannot be empty.');
      updates['name'] = trimmed;
    }
    if (accountType != null) {
      updates['account_type'] = accountType.trim().toUpperCase();
    }
    if (openingBalance != null) {
      updates['opening_balance'] = PiggyLocalCalculations.formatDecimal2(openingBalance);
    }
    if (isEmergencyFund != null) {
      updates['is_emergency_fund'] = isEmergencyFund ? 1 : 0;
    }

    await _db.update(
      'piggy_accounts',
      updates,
      where: 'id = ? AND user_id = ?',
      whereArgs: [id, defaultUserId],
    );
    return (await getAccount(id))!;
  }

  Future<void> archiveAccount(String id) async {
    final existing = await getAccount(id);
    if (existing == null) {
      throw StateError('Account not found: $id');
    }
    await _db.update(
      'piggy_accounts',
      {'is_active': 0, 'updated_at': _nowIso()},
      where: 'id = ? AND user_id = ?',
      whereArgs: [id, defaultUserId],
    );
  }

  Future<Decimal> calculateAccountBalance(String accountId) async {
    final accounts = await listAccounts(activeOnly: false);
    final transactions = await _db.query(
      'piggy_transactions',
      where: 'user_id = ?',
      whereArgs: [defaultUserId],
    );
    final result = PiggyLocalCalculations.calculateBalances(
      accounts: accounts,
      transactions: transactions,
    );
    return result.accountBalances[accountId] ?? Decimal.zero;
  }

  // ---------------------------------------------------------------------------
  // CATEGORIES & SUBCATEGORIES
  // ---------------------------------------------------------------------------

  static const List<Map<String, String>> _defaultCategories = [
    {'name': 'Salary', 'type': 'INCOME', 'color': '#4CAF50', 'icon': 'work'},
    {'name': 'Freelance', 'type': 'INCOME', 'color': '#26A69A', 'icon': 'laptop'},
    {'name': 'Investment', 'type': 'INCOME', 'color': '#42A5F5', 'icon': 'trending_up'},
    {'name': 'Other Income', 'type': 'INCOME', 'color': '#66BB6A', 'icon': 'attach_money'},
    {'name': 'Food', 'type': 'EXPENSE', 'color': '#FF7043', 'icon': 'restaurant'},
    {'name': 'Transport', 'type': 'EXPENSE', 'color': '#5C6BC0', 'icon': 'directions_car'},
    {'name': 'Shopping', 'type': 'EXPENSE', 'color': '#EC407A', 'icon': 'shopping_bag'},
    {'name': 'Bills', 'type': 'EXPENSE', 'color': '#FFA726', 'icon': 'receipt_long'},
    {'name': 'Entertainment', 'type': 'EXPENSE', 'color': '#AB47BC', 'icon': 'movie'},
    {'name': 'Health', 'type': 'EXPENSE', 'color': '#EF5350', 'icon': 'favorite'},
    {'name': 'Education', 'type': 'EXPENSE', 'color': '#29B6F6', 'icon': 'school'},
    {'name': 'Subscriptions', 'type': 'EXPENSE', 'color': '#7E57C2', 'icon': 'autorenew'},
    {'name': 'Other', 'type': 'EXPENSE', 'color': '#78909C', 'icon': 'category'},
  ];

  Future<void> seedDefaultCategoriesIfEmpty() async {
    final existing = await _db.query(
      'piggy_categories',
      columns: ['id'],
      where: 'user_id = ?',
      whereArgs: [defaultUserId],
      limit: 1,
    );
    if (existing.isNotEmpty) return;

    await _dataSource.runInTransaction((txn) async {
      final now = _nowIso();
      for (final cat in _defaultCategories) {
        await txn.insert('piggy_categories', {
          'id': _generateId('cat'),
          'user_id': defaultUserId,
          'name': cat['name'],
          'transaction_type': cat['type'],
          'color_hex': cat['color'],
          'icon_name': cat['icon'],
          'is_builtin': 1,
          'created_at': now,
          'updated_at': now,
        });
      }
    });
  }

  Future<List<CategoryModel>> listCategories({String? categoryType}) async {
    await seedDefaultCategoriesIfEmpty();
    final where = categoryType != null
        ? 'user_id = ? AND transaction_type = ?'
        : 'user_id = ?';
    final args = categoryType != null
        ? [defaultUserId, categoryType.toUpperCase()]
        : [defaultUserId];

    final rows = await _db.query(
      'piggy_categories',
      where: where,
      whereArgs: args,
      orderBy: 'is_builtin DESC, name ASC',
    );

    final result = <CategoryModel>[];
    for (final row in rows) {
      final subs = await listSubcategories(row['id'] as String);
      result.add(
        CategoryModel(
          id: row['id'] as String,
          name: row['name'] as String,
          transactionType: row['transaction_type'] as String,
          iconName: (row['icon_name'] as String?) ?? 'category',
          colorHex: (row['color_hex'] as String?) ?? '#F4A6B7',
          isBuiltin: (row['is_builtin'] as int? ?? 0) != 0,
          subcategories: subs,
        ),
      );
    }
    return result;
  }

  Future<List<SubcategoryModel>> listSubcategories(String categoryId) async {
    final rows = await _db.query(
      'piggy_subcategories',
      where: 'category_id = ? AND user_id = ?',
      whereArgs: [categoryId, defaultUserId],
      orderBy: 'name ASC',
    );
    return rows
        .map(
          (r) => SubcategoryModel(
            id: r['id'] as String,
            categoryId: r['category_id'] as String,
            name: r['name'] as String,
          ),
        )
        .toList();
  }

  Future<CategoryModel> createCategory({
    required String name,
    required String categoryType,
    String? color,
    String? icon,
  }) async {
    final trimmed = name.trim();
    if (trimmed.isEmpty) throw ArgumentError('Category name cannot be empty.');
    final type = categoryType.trim().toUpperCase();
    if (type != 'INCOME' && type != 'EXPENSE') {
      throw ArgumentError('Invalid category_type: $categoryType');
    }
    final now = _nowIso();
    final id = _generateId('cat');
    await _db.insert('piggy_categories', {
      'id': id,
      'user_id': defaultUserId,
      'name': trimmed,
      'transaction_type': type,
      'color_hex': color ?? '#F4A6B7',
      'icon_name': icon ?? 'category',
      'is_builtin': 0,
      'created_at': now,
      'updated_at': now,
    });
    return CategoryModel(
      id: id,
      name: trimmed,
      transactionType: type,
      iconName: icon ?? 'category',
      colorHex: color ?? '#F4A6B7',
      isBuiltin: false,
      subcategories: const [],
    );
  }

  Future<SubcategoryModel> createSubcategory({
    required String categoryId,
    required String name,
  }) async {
    final trimmed = name.trim();
    if (trimmed.isEmpty) throw ArgumentError('Subcategory name cannot be empty.');
    final now = _nowIso();
    final id = _generateId('sub');
    await _db.insert('piggy_subcategories', {
      'id': id,
      'category_id': categoryId,
      'user_id': defaultUserId,
      'name': trimmed,
      'created_at': now,
    });
    return SubcategoryModel(id: id, categoryId: categoryId, name: trimmed);
  }

  // ---------------------------------------------------------------------------
  // TRANSACTIONS
  // ---------------------------------------------------------------------------

  Future<List<TransactionModel>> listTransactions({
    String? q,
    String? transactionType,
    String? category,
    String? accountId,
    String? paymentMethod,
    String? startDate,
    String? endDate,
    String sortBy = 'newest',
    int limit = 50,
    int offset = 0,
  }) async {
    final whereClauses = <String>['user_id = ?', 'is_deleted = 0'];
    final args = <Object?>[defaultUserId];

    if (transactionType != null && transactionType.isNotEmpty) {
      whereClauses.add('UPPER(transaction_type) = ?');
      args.add(transactionType.toUpperCase());
    }
    if (category != null && category.isNotEmpty) {
      whereClauses.add('category = ?');
      args.add(category);
    }
    if (accountId != null && accountId.isNotEmpty) {
      whereClauses.add('account_id = ?');
      args.add(accountId);
    }
    if (paymentMethod != null && paymentMethod.isNotEmpty) {
      whereClauses.add('UPPER(payment_method) = ?');
      args.add(paymentMethod.toUpperCase());
    }
    if (startDate != null && startDate.isNotEmpty) {
      whereClauses.add('transaction_date >= ?');
      args.add(startDate);
    }
    if (endDate != null && endDate.isNotEmpty) {
      whereClauses.add('transaction_date <= ?');
      args.add(endDate);
    }
    if (q != null && q.trim().isNotEmpty) {
      final like = '%${q.trim()}%';
      whereClauses.add('(title LIKE ? OR category LIKE ? OR notes LIKE ?)');
      args.addAll([like, like, like]);
    }

    final orderBy = sortBy == 'oldest'
        ? 'transaction_date ASC, created_at ASC'
        : 'transaction_date DESC, created_at DESC';

    final rows = await _db.query(
      'piggy_transactions',
      where: whereClauses.join(' AND '),
      whereArgs: args,
      orderBy: orderBy,
      limit: limit,
      offset: offset,
    );

    return rows.map(_mapTransaction).toList();
  }

  Future<TransactionModel?> getTransaction(String id) async {
    final rows = await _db.query(
      'piggy_transactions',
      where: 'id = ? AND user_id = ? AND is_deleted = 0',
      whereArgs: [id, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) return null;
    return _mapTransaction(rows.first);
  }

  Future<TransactionModel> createTransaction({
    required String title,
    required String amount,
    required String transactionType,
    required String category,
    required String transactionDate,
    String? accountId,
    String? targetAccountId,
    String? categoryId,
    String? subcategoryId,
    String? subcategory,
    String? transactionTime,
    String? paymentMethod,
    String? notes,
    bool isSimulated = false,
  }) async {
    final trimmedTitle = title.trim();
    if (trimmedTitle.isEmpty) {
      throw ArgumentError('Transaction title cannot be empty.');
    }
    final parsedAmount = Decimal.tryParse(amount.trim());
    if (parsedAmount == null || parsedAmount <= Decimal.zero) {
      throw ArgumentError('Transaction amount must be a positive decimal.');
    }

    final now = _nowIso();
    final id = _generateId('tx');
    final record = <String, Object?>{
      'id': id,
      'user_id': defaultUserId,
      'account_id': accountId,
      'target_account_id': targetAccountId,
      'transaction_type': transactionType.trim().toUpperCase(),
      'amount': PiggyLocalCalculations.formatDecimal2(parsedAmount),
      'currency': 'INR',
      'decimal_places': 2,
      'title': trimmedTitle,
      'category': category.trim().isEmpty ? 'Other' : category.trim(),
      'transaction_date': transactionDate,
      'payment_method': paymentMethod,
      'notes': notes,
      'is_simulated': isSimulated ? 1 : 0,
      'is_reversed': 0,
      'is_deleted': 0,
      'created_at': now,
      'updated_at': now,
    };

    await _dataSource.runInTransaction((txn) async {
      await txn.insert('piggy_transactions', record);
    });

    return _mapTransaction(record);
  }

  Future<TransactionModel> updateTransaction(
    String id, {
    String? title,
    String? amount,
    String? transactionType,
    String? category,
    String? categoryId,
    String? subcategoryId,
    String? subcategory,
    String? transactionDate,
    String? transactionTime,
    String? paymentMethod,
    String? notes,
    String? accountId,
  }) async {
    final existing = await getTransaction(id);
    if (existing == null) {
      throw StateError('Transaction not found: $id');
    }

    final updates = <String, Object?>{'updated_at': _nowIso()};
    if (title != null) {
      final trimmed = title.trim();
      if (trimmed.isEmpty) throw ArgumentError('Title cannot be empty.');
      updates['title'] = trimmed;
    }
    if (amount != null) {
      final parsed = Decimal.tryParse(amount.trim());
      if (parsed == null || parsed <= Decimal.zero) {
        throw ArgumentError('Amount must be positive.');
      }
      updates['amount'] = PiggyLocalCalculations.formatDecimal2(parsed);
    }
    if (transactionType != null) {
      updates['transaction_type'] = transactionType.trim().toUpperCase();
    }
    if (category != null) updates['category'] = category.trim();
    if (transactionDate != null) updates['transaction_date'] = transactionDate;
    if (paymentMethod != null) updates['payment_method'] = paymentMethod;
    if (notes != null) updates['notes'] = notes;
    if (accountId != null) updates['account_id'] = accountId;

    await _dataSource.runInTransaction((txn) async {
      await txn.update(
        'piggy_transactions',
        updates,
        where: 'id = ? AND user_id = ?',
        whereArgs: [id, defaultUserId],
      );
    });

    return (await getTransaction(id))!;
  }

  Future<void> deleteTransaction(String id) async {
    await _dataSource.runInTransaction((txn) async {
      await txn.update(
        'piggy_transactions',
        {'is_deleted': 1, 'updated_at': _nowIso()},
        where: 'id = ? AND user_id = ?',
        whereArgs: [id, defaultUserId],
      );
    });
  }

  Future<void> reverseTransaction(String id) async {
    await _dataSource.runInTransaction((txn) async {
      await txn.update(
        'piggy_transactions',
        {'is_reversed': 1, 'updated_at': _nowIso()},
        where: 'id = ? AND user_id = ?',
        whereArgs: [id, defaultUserId],
      );
    });
  }

  TransactionModel _mapTransaction(Map<String, Object?> r) {
    return TransactionModel(
      id: r['id'] as String,
      transactionType: r['transaction_type'] as String,
      amount: PiggyDatabase.decimalFromStorage(r['amount']).toStringAsFixed(2),
      title: r['title'] as String,
      category: r['category'] as String,
      transactionDate: r['transaction_date'] as String,
      paymentMethod: r['payment_method'] as String?,
      notes: r['notes'] as String?,
      isSimulated: (r['is_simulated'] as int? ?? 0) != 0,
    );
  }

  // ---------------------------------------------------------------------------
  // DASHBOARD AGGREGATION
  // ---------------------------------------------------------------------------

  Future<PiggyDashboardData> fetchDashboardData({
    ReportingPeriod period = ReportingPeriod.thisMonth,
  }) async {
    final now = DateTime.now();
    final range = _periodRange(period, now);

    final accounts = await listAccounts(activeOnly: true);
    final allTxRows = await _db.query(
      'piggy_transactions',
      where: 'user_id = ?',
      whereArgs: [defaultUserId],
      orderBy: 'transaction_date DESC, created_at DESC',
    );
    final jarRows = await _db.query(
      'piggy_savings_jars',
      columns: ['id'],
      where: 'user_id = ?',
      whereArgs: [defaultUserId],
    );
    final jarIds = jarRows.map((r) => r['id'] as String).toSet();

    final balances = PiggyLocalCalculations.calculateBalances(
      accounts: accounts,
      transactions: allTxRows,
      jarIds: jarIds,
    );

    final summary = PiggyLocalCalculations.summarizePeriodTransactions(
      transactions: allTxRows,
      startDate: range.$1,
      endDate: range.$2,
    );

    final recentRows = allTxRows
        .where((r) => (r['is_deleted'] as int? ?? 0) == 0)
        .take(5)
        .map(_mapTransaction)
        .toList();

    final categoryBreakdown = <String, String>{
      for (final e in summary.categoryExpenses.entries)
        e.key: e.value.toStringAsFixed(2),
    };

    final refDate =
        '${now.year.toString().padLeft(4, '0')}-${now.month.toString().padLeft(2, '0')}-${now.day.toString().padLeft(2, '0')}';

    return PiggyDashboardData(
      currency: 'INR',
      locale: 'en-IN',
      referenceDate: refDate,
      period: PeriodInfo(
        key: period.apiValue,
        label: period.label,
        startDate: range.$1,
        endDate: range.$2,
      ),
      balance: BalanceSummary(
        availableBalance: balances.availableBalance.toStringAsFixed(2),
        emergencyFundBalance: balances.emergencyFundBalance.toStringAsFixed(2),
        openingBalanceTotal: '0.00',
        totalIncomeAllTime: balances.totalIncomeAllTime.toStringAsFixed(2),
        totalExpenseAllTime: balances.totalExpenseAllTime.toStringAsFixed(2),
      ),
      summaries: PeriodFinancialSummary(
        income: summary.income.toStringAsFixed(2),
        expenses: summary.expenses.toStringAsFixed(2),
        netSavings: summary.netSavings.toStringAsFixed(2),
        savingsRate: summary.savingsRate.toStringAsFixed(2),
        previousPeriodIncome: '0.00',
        previousPeriodExpenses: '0.00',
      ),
      chartSeries: const [],
      savingsGoals: SavingsGoalsOverview.fromJson(const {}),
      budget: BudgetOverviewModel.fromJson(const {}),
      upcomingBills: const [],
      recentTransactions: recentRows,
      insights: const [],
      notificationsUnreadCount: 0,
      categoryBreakdown: categoryBreakdown,
    );
  }

  (String, String) _periodRange(ReportingPeriod period, DateTime now) {
    String fmt(DateTime d) =>
        '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

    switch (period) {
      case ReportingPeriod.thisMonth:
        final start = DateTime(now.year, now.month, 1);
        final end = DateTime(now.year, now.month + 1, 0);
        return (fmt(start), fmt(end));
      case ReportingPeriod.lastMonth:
        final start = DateTime(now.year, now.month - 1, 1);
        final end = DateTime(now.year, now.month, 0);
        return (fmt(start), fmt(end));
      case ReportingPeriod.last3Months:
        final start = DateTime(now.year, now.month - 2, 1);
        final end = DateTime(now.year, now.month + 1, 0);
        return (fmt(start), fmt(end));
      case ReportingPeriod.last6Months:
        final start = DateTime(now.year, now.month - 5, 1);
        final end = DateTime(now.year, now.month + 1, 0);
        return (fmt(start), fmt(end));
      case ReportingPeriod.thisYear:
        final start = DateTime(now.year, 1, 1);
        final end = DateTime(now.year, 12, 31);
        return (fmt(start), fmt(end));
    }
  }
}
