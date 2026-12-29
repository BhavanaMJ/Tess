import 'dart:convert';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';

import '../../domain/entities/category.dart';
import 'attire_database_schema.dart';

/// Exception thrown when a local Attire SQLite operation fails.
class AttireDatabaseException implements Exception {
  final String message;
  final Object? cause;

  const AttireDatabaseException(this.message, [this.cause]);

  @override
  String toString() => cause == null
      ? 'AttireDatabaseException: $message'
      : 'AttireDatabaseException: $message ($cause)';
}

/// Manages Attire's on-device SQLite database lifecycle, migrations, and transactions.
class AttireDatabase {
  static const String databaseName = 'attire_local.db';

  Database? _db;
  String? _dbPath;

  AttireDatabase();

  bool get isOpen => _db != null && _db!.isOpen;

  String? get databasePath => _dbPath;

  /// Returns the currently open [Database] or throws [AttireDatabaseException].
  Database get database {
    final db = _db;
    if (db == null || !db.isOpen) {
      throw const AttireDatabaseException(
          'Database is not open. Call open() first.');
    }
    return db;
  }

  /// Resolves the default application-private database path.
  static Future<String> resolveDefaultPath() async {
    final dir = await getApplicationDocumentsDirectory();
    return p.join(dir.path, databaseName);
  }

  /// Opens the local Attire SQLite database, creating or migrating as needed.
  ///
  /// Repeated calls when already open return the existing [Database] instance.
  Future<Database> open({
    String? overridePath,
    DatabaseFactory? factory,
    int? targetVersion,
  }) async {
    if (_db != null && _db!.isOpen) {
      return _db!;
    }

    try {
      final path = overridePath ?? await resolveDefaultPath();
      _dbPath = path;
      final version = targetVersion ?? AttireDatabaseSchema.currentVersion;
      final dbFactory = factory ?? databaseFactory;

      _db = await dbFactory.openDatabase(
        path,
        options: OpenDatabaseOptions(
          version: version,
          onConfigure: (db) async {
            await db.execute('PRAGMA foreign_keys = ON;');
          },
          onCreate: (db, createdVersion) async {
            await _applyMigrations(db, 1, createdVersion);
            await _seedDefaultCategories(db);
          },
          onUpgrade: (db, oldVersion, newVersion) async {
            await _applyMigrations(db, oldVersion + 1, newVersion);
            await _seedDefaultCategories(db);
          },
        ),
      );
      await _seedDefaultCategories(_db!);
      return _db!;
    } catch (e) {
      throw AttireDatabaseException('Failed to open local Attire database', e);
    }
  }

  Future<void> _applyMigrations(
      Database db, int fromVersion, int toVersion) async {
    for (var v = fromVersion; v <= toVersion; v++) {
      final statements = AttireDatabaseSchema.migrations[v];
      if (statements == null) {
        throw AttireDatabaseException(
            'Missing migration definition for version $v');
      }
      for (final sql in statements) {
        await db.execute(sql);
      }
    }
  }

  /// Idempotently seeds the 10 standard wardrobe categories without overwriting user edits.
  Future<void> _seedDefaultCategories(Database db) async {
    final now = DateTime.now().toUtc().toIso8601String();
    await db.transaction((txn) async {
      for (final cat in WardrobeCategory.defaultCategories) {
        await txn.insert(
          'wardrobe_categories',
          {
            'id': cat.id,
            'user_id': null,
            'name': cat.name,
            'icon_name': cat.iconName,
            'parent_category_id': cat.parentCategoryId,
            'subcategories_json': jsonEncode(cat.subcategories),
            'order_index': cat.orderIndex,
            'created_at': now,
          },
          conflictAlgorithm: ConflictAlgorithm.ignore,
        );
      }
    });
  }

  /// Executes [action] inside an atomic SQLite transaction.
  Future<T> runInTransaction<T>(
      Future<T> Function(Transaction txn) action) async {
    final db = database;
    return db.transaction<T>(action);
  }

  /// Closes the database if open.
  Future<void> close() async {
    final db = _db;
    if (db != null && db.isOpen) {
      await db.close();
    }
    _db = null;
  }
}
