import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

import 'package:decimal/decimal.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import '../../features/dashboard/models/dashboard_models.dart';
import '../datasources/local_piggy_data_source.dart';
import 'piggy_database.dart';
import 'piggy_local_calculations.dart';
import 'piggy_local_jars_repository.dart';
import 'piggy_local_budget_repository.dart';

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

  Future<List<Map<String, Object?>>> listAccounts(
      {bool activeOnly = true}) async {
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
      'opening_balance':
          PiggyLocalCalculations.formatDecimal2(openingBalance ?? Decimal.zero),
      'currency': 'INR',
      'decimal_places': 2,
      'is_emergency_fund':
          (isEmergencyFund || normalizedType == 'EMERGENCY_FUND') ? 1 : 0,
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
      updates['opening_balance'] =
          PiggyLocalCalculations.formatDecimal2(openingBalance);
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
    {
      'name': 'Freelance',
      'type': 'INCOME',
      'color': '#26A69A',
      'icon': 'laptop'
    },
    {
      'name': 'Investment',
      'type': 'INCOME',
      'color': '#42A5F5',
      'icon': 'trending_up'
    },
    {
      'name': 'Other Income',
      'type': 'INCOME',
      'color': '#66BB6A',
      'icon': 'attach_money'
    },
    {
      'name': 'Food',
      'type': 'EXPENSE',
      'color': '#FF7043',
      'icon': 'restaurant'
    },
    {
      'name': 'Transport',
      'type': 'EXPENSE',
      'color': '#5C6BC0',
      'icon': 'directions_car'
    },
    {
      'name': 'Shopping',
      'type': 'EXPENSE',
      'color': '#EC407A',
      'icon': 'shopping_bag'
    },
    {
      'name': 'Bills',
      'type': 'EXPENSE',
      'color': '#FFA726',
      'icon': 'receipt_long'
    },
    {
      'name': 'Entertainment',
      'type': 'EXPENSE',
      'color': '#AB47BC',
      'icon': 'movie'
    },
    {
      'name': 'Health',
      'type': 'EXPENSE',
      'color': '#EF5350',
      'icon': 'favorite'
    },
    {
      'name': 'Education',
      'type': 'EXPENSE',
      'color': '#29B6F6',
      'icon': 'school'
    },
    {
      'name': 'Subscriptions',
      'type': 'EXPENSE',
      'color': '#7E57C2',
      'icon': 'autorenew'
    },
    {
      'name': 'Other',
      'type': 'EXPENSE',
      'color': '#78909C',
      'icon': 'category'
    },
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
    await seedDefaultCategoriesIfEmpty();
    final trimmed = name.trim();
    if (trimmed.isEmpty) throw ArgumentError('Category name cannot be empty.');
    final type = categoryType.trim().toUpperCase();
    if (type != 'INCOME' && type != 'EXPENSE') {
      throw ArgumentError('Invalid category_type: $categoryType');
    }
    final dup = await _db.query(
      'piggy_categories',
      columns: ['id'],
      where: 'user_id = ? AND transaction_type = ? AND LOWER(name) = LOWER(?)',
      whereArgs: [defaultUserId, type, trimmed],
      limit: 1,
    );
    if (dup.isNotEmpty) {
      throw ArgumentError('Category "$trimmed" already exists.');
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

  Future<CategoryModel> updateCategory(
    String categoryId, {
    String? name,
    String? color,
    String? icon,
  }) async {
    final rows = await _db.query(
      'piggy_categories',
      where: 'id = ? AND user_id = ?',
      whereArgs: [categoryId, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) {
      throw StateError('Category not found: $categoryId');
    }
    final existing = rows.first;
    if ((existing['is_builtin'] as int? ?? 0) != 0) {
      throw ArgumentError('Built-in categories cannot be modified.');
    }

    final oldName = existing['name'] as String;
    final txType = existing['transaction_type'] as String;
    final newName = name != null ? name.trim() : oldName;
    if (newName.isEmpty) {
      throw ArgumentError('Category name cannot be empty.');
    }

    if (newName.toLowerCase() != oldName.toLowerCase()) {
      final dup = await _db.query(
        'piggy_categories',
        columns: ['id'],
        where:
            'user_id = ? AND transaction_type = ? AND LOWER(name) = LOWER(?) AND id != ?',
        whereArgs: [defaultUserId, txType, newName, categoryId],
        limit: 1,
      );
      if (dup.isNotEmpty) {
        throw ArgumentError('Category "$newName" already exists.');
      }
    }

    final now = _nowIso();
    final newColor = color ?? (existing['color_hex'] as String? ?? '#F4A6B7');
    final newIcon = icon ?? (existing['icon_name'] as String? ?? 'category');

    await _dataSource.runInTransaction((txn) async {
      await txn.update(
        'piggy_categories',
        {
          'name': newName,
          'color_hex': newColor,
          'icon_name': newIcon,
          'updated_at': now,
        },
        where: 'id = ? AND user_id = ?',
        whereArgs: [categoryId, defaultUserId],
      );
      if (newName != oldName) {
        await txn.update(
          'piggy_transactions',
          {'category': newName, 'updated_at': now},
          where: 'user_id = ? AND category = ? AND UPPER(transaction_type) = ?',
          whereArgs: [defaultUserId, oldName, txType],
        );
      }
    });

    final subs = await listSubcategories(categoryId);
    return CategoryModel(
      id: categoryId,
      name: newName,
      transactionType: txType,
      iconName: newIcon,
      colorHex: newColor,
      isBuiltin: false,
      subcategories: subs,
    );
  }

  Future<void> deleteCategory(String categoryId) async {
    final rows = await _db.query(
      'piggy_categories',
      where: 'id = ? AND user_id = ?',
      whereArgs: [categoryId, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) {
      throw StateError('Category not found: $categoryId');
    }
    final existing = rows.first;
    if ((existing['is_builtin'] as int? ?? 0) != 0) {
      throw ArgumentError('Built-in categories cannot be deleted.');
    }

    final oldName = existing['name'] as String;
    final txType = existing['transaction_type'] as String;
    final fallbackCategory = txType == 'INCOME' ? 'Other' : 'Other';
    final now = _nowIso();

    await _dataSource.runInTransaction((txn) async {
      await txn.update(
        'piggy_transactions',
        {'category': fallbackCategory, 'updated_at': now},
        where: 'user_id = ? AND category = ? AND UPPER(transaction_type) = ?',
        whereArgs: [defaultUserId, oldName, txType],
      );
      await txn.delete(
        'piggy_subcategories',
        where: 'category_id = ? AND user_id = ?',
        whereArgs: [categoryId, defaultUserId],
      );
      await txn.delete(
        'piggy_categories',
        where: 'id = ? AND user_id = ?',
        whereArgs: [categoryId, defaultUserId],
      );
    });
  }

  Future<SubcategoryModel> createSubcategory({
    required String categoryId,
    required String name,
  }) async {
    final parent = await _db.query(
      'piggy_categories',
      columns: ['id'],
      where: 'id = ? AND user_id = ?',
      whereArgs: [categoryId, defaultUserId],
      limit: 1,
    );
    if (parent.isEmpty) {
      throw StateError('Parent category not found: $categoryId');
    }
    final trimmed = name.trim();
    if (trimmed.isEmpty) {
      throw ArgumentError('Subcategory name cannot be empty.');
    }

    final dup = await _db.query(
      'piggy_subcategories',
      columns: ['id'],
      where: 'category_id = ? AND user_id = ? AND LOWER(name) = LOWER(?)',
      whereArgs: [categoryId, defaultUserId, trimmed],
      limit: 1,
    );
    if (dup.isNotEmpty) {
      throw ArgumentError('Subcategory "$trimmed" already exists.');
    }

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

  Future<SubcategoryModel> updateSubcategory(
    String subcategoryId, {
    required String name,
  }) async {
    final rows = await _db.query(
      'piggy_subcategories',
      where: 'id = ? AND user_id = ?',
      whereArgs: [subcategoryId, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) {
      throw StateError('Subcategory not found: $subcategoryId');
    }
    final existing = rows.first;
    final categoryId = existing['category_id'] as String;
    final trimmed = name.trim();
    if (trimmed.isEmpty) {
      throw ArgumentError('Subcategory name cannot be empty.');
    }
    final dup = await _db.query(
      'piggy_subcategories',
      columns: ['id'],
      where:
          'category_id = ? AND user_id = ? AND LOWER(name) = LOWER(?) AND id != ?',
      whereArgs: [categoryId, defaultUserId, trimmed, subcategoryId],
      limit: 1,
    );
    if (dup.isNotEmpty) {
      throw ArgumentError('Subcategory "$trimmed" already exists.');
    }

    await _db.update(
      'piggy_subcategories',
      {'name': trimmed},
      where: 'id = ? AND user_id = ?',
      whereArgs: [subcategoryId, defaultUserId],
    );
    return SubcategoryModel(
        id: subcategoryId, categoryId: categoryId, name: trimmed);
  }

  Future<void> deleteSubcategory(String subcategoryId) async {
    final deleted = await _db.delete(
      'piggy_subcategories',
      where: 'id = ? AND user_id = ?',
      whereArgs: [subcategoryId, defaultUserId],
    );
    if (deleted == 0) {
      throw StateError('Subcategory not found: $subcategoryId');
    }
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

    final counts = await _loadAttachmentCounts();
    return rows
        .map((r) =>
            _mapTransaction(r, attachmentCount: counts[r['id'] as String] ?? 0))
        .toList();
  }

  Future<String> exportTransactionsCsv({
    String? q,
    String? transactionType,
    String? category,
    String? accountId,
    String? paymentMethod,
    String? startDate,
    String? endDate,
    String sortBy = 'newest',
  }) async {
    final rows = await listTransactions(
      q: q,
      transactionType: transactionType,
      category: category,
      accountId: accountId,
      paymentMethod: paymentMethod,
      startDate: startDate,
      endDate: endDate,
      sortBy: sortBy,
      limit: 10000,
      offset: 0,
    );
    String esc(String v) => '"${v.replaceAll('"', '""')}"';
    final buf = StringBuffer(
      'Transaction Date,Transaction Type,Amount,Currency,Category,Subcategory,Description,Payment Method,Notes\n',
    );
    for (final tx in rows) {
      buf.writeln(
        [
          esc(tx.transactionDate),
          esc(tx.transactionType),
          esc(tx.amount),
          esc(tx.currency),
          esc(tx.category),
          esc(tx.subcategory ?? ''),
          esc(tx.title),
          esc(tx.paymentMethod ?? ''),
          esc(tx.notes ?? ''),
        ].join(','),
      );
    }
    return buf.toString();
  }

  Future<TransactionModel?> getTransaction(String id) async {
    final rows = await _db.query(
      'piggy_transactions',
      where: 'id = ? AND user_id = ? AND is_deleted = 0',
      whereArgs: [id, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) return null;
    final counts = await _loadAttachmentCounts(transactionId: id);
    return _mapTransaction(rows.first, attachmentCount: counts[id] ?? 0);
  }

  Future<Map<String, int>> _loadAttachmentCounts(
      {String? transactionId}) async {
    final where = transactionId != null
        ? 'user_id = ? AND transaction_id = ?'
        : 'user_id = ?';
    final args = transactionId != null
        ? [defaultUserId, transactionId]
        : [defaultUserId];
    final rows = await _db.rawQuery(
      'SELECT transaction_id, COUNT(*) AS cnt FROM piggy_transaction_attachments WHERE $where GROUP BY transaction_id',
      args,
    );
    return {
      for (final r in rows)
        r['transaction_id'] as String: (r['cnt'] as int? ?? 0),
    };
  }

  // ---------------------------------------------------------------------------
  // ATTACHMENTS
  // ---------------------------------------------------------------------------

  static String _sanitizeFilename(String raw) {
    final base = p.basename(raw.trim());
    final cleaned = base.replaceAll(RegExp(r'[^A-Za-z0-9._-]'), '_');
    if (cleaned.isEmpty || cleaned == '.' || cleaned == '..') {
      return 'attachment.bin';
    }
    return cleaned;
  }

  static String _inferContentType(String filename) {
    final lower = filename.toLowerCase();
    if (lower.endsWith('.png')) return 'image/png';
    if (lower.endsWith('.jpg') || lower.endsWith('.jpeg')) return 'image/jpeg';
    if (lower.endsWith('.webp')) return 'image/webp';
    if (lower.endsWith('.gif')) return 'image/gif';
    if (lower.endsWith('.pdf')) return 'application/pdf';
    return 'application/octet-stream';
  }

  String _attachmentsDirPath() {
    final dbDir = p.dirname(_db.path);
    return p.join(dbDir, 'piggy_attachments', defaultUserId);
  }

  Future<AttachmentModel> saveTransactionAttachment({
    required String transactionId,
    required String filename,
    required Uint8List bytes,
    String? contentType,
  }) async {
    if (bytes.isEmpty) {
      throw ArgumentError('Attachment file cannot be empty.');
    }
    final tx = await getTransaction(transactionId);
    if (tx == null) {
      throw StateError('Transaction not found: $transactionId');
    }

    final safeName = _sanitizeFilename(filename);
    final resolvedType = contentType ?? _inferContentType(safeName);
    final id = _generateId('att');
    final dir = Directory(_attachmentsDirPath());
    await dir.create(recursive: true);
    final filePath = p.join(dir.path, '${id}_$safeName');
    await File(filePath).writeAsBytes(bytes, flush: true);

    final now = _nowIso();
    await _db.insert('piggy_transaction_attachments', {
      'id': id,
      'transaction_id': transactionId,
      'user_id': defaultUserId,
      'storage_key': filePath,
      'filename': safeName,
      'content_type': resolvedType,
      'size_bytes': bytes.length,
      'created_at': now,
    });

    return AttachmentModel(
      id: id,
      transactionId: transactionId,
      filename: safeName,
      contentType: resolvedType,
      sizeBytes: bytes.length,
      createdAt: now,
    );
  }

  Future<List<AttachmentModel>> listTransactionAttachments(
      String transactionId) async {
    final rows = await _db.query(
      'piggy_transaction_attachments',
      where: 'transaction_id = ? AND user_id = ?',
      whereArgs: [transactionId, defaultUserId],
      orderBy: 'created_at DESC',
    );
    return rows
        .map(
          (r) => AttachmentModel(
            id: r['id'] as String,
            transactionId: r['transaction_id'] as String,
            filename: r['filename'] as String,
            contentType: r['content_type'] as String,
            sizeBytes: r['size_bytes'] as int? ?? 0,
            createdAt: r['created_at'] as String,
          ),
        )
        .toList();
  }

  Future<Uint8List> readAttachmentBytes(String attachmentId) async {
    final rows = await _db.query(
      'piggy_transaction_attachments',
      where: 'id = ? AND user_id = ?',
      whereArgs: [attachmentId, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) {
      throw StateError('Attachment not found: $attachmentId');
    }
    final storageKey = rows.first['storage_key'] as String;
    final file = File(storageKey);
    if (!await file.exists()) {
      throw StateError('Attachment file is missing on disk.');
    }
    return file.readAsBytes();
  }

  Future<void> deleteAttachment(String attachmentId) async {
    final rows = await _db.query(
      'piggy_transaction_attachments',
      where: 'id = ? AND user_id = ?',
      whereArgs: [attachmentId, defaultUserId],
      limit: 1,
    );
    if (rows.isEmpty) return;
    final storageKey = rows.first['storage_key'] as String;
    await _db.delete(
      'piggy_transaction_attachments',
      where: 'id = ? AND user_id = ?',
      whereArgs: [attachmentId, defaultUserId],
    );
    final file = File(storageKey);
    if (await file.exists()) {
      await file.delete();
    }
  }

  /// Current actionable alerts derived from local records. No OS-push scheduler.
  Future<List<Map<String,dynamic>>> listLocalNotifications({DateTime? referenceDate}) async {
    final now=referenceDate??DateTime.now();
    final cutoff=_fmtDate(now.add(const Duration(days:7)));
    final reminders=await _db.query('piggy_reminders',
      where:"user_id=? AND status='PENDING' AND reminder_date<=?",
      whereArgs:[defaultUserId,cutoff],orderBy:'reminder_date ASC');
    final bills=await _db.query('piggy_bills',
      where:"user_id=? AND status IN ('SCHEDULED','CONFIRMED','OVERDUE') AND due_date<=?",
      whereArgs:[defaultUserId,cutoff],orderBy:'due_date ASC');
    return [
      ...reminders.map((r)=><String,dynamic>{'id':r['id'],'title':r['title'],
        'message':'Reminder: ${r['reminder_date']}${r['reminder_time']==null?'':' · ${r['reminder_time']}'}'}),
      ...bills.map((r)=><String,dynamic>{'id':r['id'],'title':r['name'],
        'message':'Bill: ₹${r['amount']} due ${r['due_date']}'}),
    ];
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

  TransactionModel _mapTransaction(
    Map<String, Object?> r, {
    int attachmentCount = 0,
  }) {
    return TransactionModel(
      id: r['id'] as String,
      transactionType: r['transaction_type'] as String,
      amount: PiggyDatabase.decimalFromStorage(r['amount']).toStringAsFixed(2),
      title: r['title'] as String,
      category: r['category'] as String,
      transactionDate: r['transaction_date'] as String,
      paymentMethod: r['payment_method'] as String?,
      notes: r['notes'] as String?,
      attachmentCount: attachmentCount,
      isSimulated: (r['is_simulated'] as int? ?? 0) != 0,
    );
  }

  // ---------------------------------------------------------------------------
  // DASHBOARD AGGREGATION
  // ---------------------------------------------------------------------------

  static const List<String> _monthNames = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];

  static (int, int) _shiftMonth(int year, int month, int delta) {
    final total = (year * 12 + (month - 1)) + delta;
    return (total ~/ 12, (total % 12) + 1);
  }

  static String _fmtDate(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  static (DateTime, DateTime) _monthBounds(int year, int month) =>
      (DateTime(year, month, 1), DateTime(year, month + 1, 0));

  Future<PiggyDashboardData> fetchDashboardData({
    ReportingPeriod period = ReportingPeriod.thisMonth,
    DateTime? referenceDate,
  }) async {
    final now = referenceDate ?? DateTime.now();
    final resolved = _resolvePeriod(period, now);
    final startStr = _fmtDate(resolved.start);
    final endStr = _fmtDate(resolved.end);
    final prevStartStr = _fmtDate(resolved.prevStart);
    final prevEndStr = _fmtDate(resolved.prevEnd);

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

    var openingTotal = Decimal.zero;
    for (final acc in accounts) {
      if ((acc['is_active'] as int? ?? 1) == 0) continue;
      final isEmergency = (acc['is_emergency_fund'] as int? ?? 0) != 0 ||
          (acc['account_type'] as String? ?? '') == 'EMERGENCY_FUND';
      if (!isEmergency) {
        openingTotal +=
            PiggyLocalCalculations.toDecimal(acc['opening_balance']);
      }
    }

    final summary = PiggyLocalCalculations.summarizePeriodTransactions(
      transactions: allTxRows,
      startDate: startStr,
      endDate: endStr,
    );
    final prevSummary = PiggyLocalCalculations.summarizePeriodTransactions(
      transactions: allTxRows,
      startDate: prevStartStr,
      endDate: prevEndStr,
    );

    final chartSeries = <MonthlyChartPoint>[];
    for (var offset = -(resolved.chartMonths - 1); offset <= 0; offset++) {
      final (my, mm) =
          _shiftMonth(resolved.end.year, resolved.end.month, offset);
      final (ms, me) = _monthBounds(my, mm);
      final msSum = PiggyLocalCalculations.summarizePeriodTransactions(
        transactions: allTxRows,
        startDate: _fmtDate(ms),
        endDate: _fmtDate(me),
      );
      chartSeries.add(
        MonthlyChartPoint(
          monthKey:
              '${my.toString().padLeft(4, '0')}-${mm.toString().padLeft(2, '0')}',
          label: '${_monthNames[mm - 1]} ${my.toString().substring(2)}',
          income: msSum.income.toStringAsFixed(2),
          expenses: msSum.expenses.toStringAsFixed(2),
          netSavings: msSum.netSavings.toStringAsFixed(2),
        ),
      );
    }

    final counts = await _loadAttachmentCounts();
    final recentRows = allTxRows
        .where(PiggyLocalCalculations.isEffectiveTransaction)
        .take(10)
        .map((r) =>
            _mapTransaction(r, attachmentCount: counts[r['id'] as String] ?? 0))
        .toList();

    final categoryBreakdown = <String, String>{
      for (final e in summary.categoryExpenses.entries)
        e.key: e.value.toStringAsFixed(2),
    };

    final jars = await PiggyLocalJarsRepository(_dataSource).listJars();
    final visibleJars = jars.where((jar) => jar.status != 'ARCHIVED').toList();
    var totalTarget = Decimal.zero;
    var totalSaved = Decimal.zero;
    for (final jar in visibleJars) {
      totalTarget += PiggyLocalCalculations.toDecimal(jar.targetAmount);
      totalSaved += PiggyLocalCalculations.toDecimal(jar.savedAmount);
    }
    final progress = totalTarget > Decimal.zero
        ? ((totalSaved * Decimal.fromInt(100)) / totalTarget)
            .toDecimal(scaleOnInfinitePrecision: 4).round(scale: 2)
        : Decimal.zero;

    // Only show a plan matching the selected dashboard period exactly.
    // Never aggregate overlapping plans: this could count the same limit twice.
    final plans = await PiggyLocalBudgetRepository(_dataSource).listBudgetPlans();
    final matching = plans.where((plan) =>
        plan.status == 'ACTIVE' &&
        plan.startDate == startStr &&
        plan.endDate == endStr).toList();
    final plan = matching.length == 1 ? matching.first : null;
    final budgetOverview = plan == null
        ? BudgetOverviewModel.fromJson(const {})
        : BudgetOverviewModel(
            hasBudget: true,
            periodMonth: startStr.substring(0, 7),
            overallBudget: plan.effectiveLimit,
            actualSpending: plan.actualSpending,
            remainingAmount: plan.remainingAmount,
            utilizationPct: plan.utilizationPct,
            warningState: (double.tryParse(plan.utilizationPct) ?? 0) >= 100
                ? 'EXCEEDED'
                : (double.tryParse(plan.utilizationPct) ?? 0) >= 80
                    ? 'WARNING' : 'NORMAL',
            categoryHighlights: plan.categorySummaries.map((category) =>
                BudgetCategoryHighlight(
                  category: category.category,
                  budgetAmount: category.effectiveLimit,
                  actualSpending: category.actualSpending,
                  utilizationPct: category.utilizationPct,
                  status: category.status,
                )).toList(),
          );

    return PiggyDashboardData(
      currency: 'INR',
      locale: 'en-IN',
      referenceDate: _fmtDate(now),
      period: PeriodInfo(
        key: period.apiValue,
        label: period.label,
        startDate: startStr,
        endDate: endStr,
      ),
      balance: BalanceSummary(
        availableBalance: balances.availableBalance.toStringAsFixed(2),
        emergencyFundBalance: balances.emergencyFundBalance.toStringAsFixed(2),
        openingBalanceTotal: openingTotal.toStringAsFixed(2),
        totalIncomeAllTime: balances.totalIncomeAllTime.toStringAsFixed(2),
        totalExpenseAllTime: balances.totalExpenseAllTime.toStringAsFixed(2),
      ),
      summaries: PeriodFinancialSummary(
        income: summary.income.toStringAsFixed(2),
        expenses: summary.expenses.toStringAsFixed(2),
        netSavings: summary.netSavings.toStringAsFixed(2),
        savingsRate: summary.savingsRate.toStringAsFixed(2),
        previousPeriodIncome: prevSummary.income.toStringAsFixed(2),
        previousPeriodExpenses: prevSummary.expenses.toStringAsFixed(2),
      ),
      chartSeries: chartSeries,
      savingsGoals: SavingsGoalsOverview(
        activeCount: visibleJars.where((jar) => jar.status == 'ACTIVE').length,
        totalSaved: totalSaved.toStringAsFixed(2),
        totalTarget: totalTarget.toStringAsFixed(2),
        overallProgressPct: progress.toStringAsFixed(2),
        jars: visibleJars,
      ),
      budget: budgetOverview,
      upcomingBills: const [],
      recentTransactions: recentRows,
      insights: const [],
      notificationsUnreadCount: (await listLocalNotifications(referenceDate: now)).length,
      categoryBreakdown: categoryBreakdown,
    );
  }

  ({
    DateTime start,
    DateTime end,
    DateTime prevStart,
    DateTime prevEnd,
    int chartMonths,
  }) _resolvePeriod(ReportingPeriod period, DateTime now) {
    final y = now.year;
    final m = now.month;
    switch (period) {
      case ReportingPeriod.thisMonth:
        final (s, e) = _monthBounds(y, m);
        final (py, pm) = _shiftMonth(y, m, -1);
        final (ps, pe) = _monthBounds(py, pm);
        return (start: s, end: e, prevStart: ps, prevEnd: pe, chartMonths: 6);
      case ReportingPeriod.lastMonth:
        final (ly, lm) = _shiftMonth(y, m, -1);
        final (s, e) = _monthBounds(ly, lm);
        final (py, pm) = _shiftMonth(ly, lm, -1);
        final (ps, pe) = _monthBounds(py, pm);
        return (start: s, end: e, prevStart: ps, prevEnd: pe, chartMonths: 6);
      case ReportingPeriod.last3Months:
        final (sy, sm) = _shiftMonth(y, m, -2);
        final (s, _) = _monthBounds(sy, sm);
        final (_, e) = _monthBounds(y, m);
        final (psy, psm) = _shiftMonth(sy, sm, -3);
        final (pey, pem) = _shiftMonth(sy, sm, -1);
        final (ps, _) = _monthBounds(psy, psm);
        final (_, pe) = _monthBounds(pey, pem);
        return (start: s, end: e, prevStart: ps, prevEnd: pe, chartMonths: 3);
      case ReportingPeriod.last6Months:
        final (sy, sm) = _shiftMonth(y, m, -5);
        final (s, _) = _monthBounds(sy, sm);
        final (_, e) = _monthBounds(y, m);
        final (psy, psm) = _shiftMonth(sy, sm, -6);
        final (pey, pem) = _shiftMonth(sy, sm, -1);
        final (ps, _) = _monthBounds(psy, psm);
        final (_, pe) = _monthBounds(pey, pem);
        return (start: s, end: e, prevStart: ps, prevEnd: pe, chartMonths: 6);
      case ReportingPeriod.thisYear:
        return (
          start: DateTime(y, 1, 1),
          end: DateTime(y, 12, 31),
          prevStart: DateTime(y - 1, 1, 1),
          prevEnd: DateTime(y - 1, 12, 31),
          chartMonths: m,
        );
    }
  }
}
