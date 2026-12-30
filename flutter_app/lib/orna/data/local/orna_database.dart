import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';

import 'orna_database_schema.dart';

/// Exception thrown when an Orna SQLite operation fails.
class OrnaDatabaseException implements Exception {
  final String message;
  final Object? cause;

  const OrnaDatabaseException(this.message, [this.cause]);

  @override
  String toString() => cause == null
      ? 'OrnaDatabaseException: $message'
      : 'OrnaDatabaseException: $message ($cause)';
}

/// Manages Orna's independent on-device SQLite database lifecycle and migrations.
class OrnaDatabase {
  static const String databaseName = 'orna_local.db';

  Database? _db;
  String? _dbPath;

  OrnaDatabase();

  bool get isOpen => _db != null && _db!.isOpen;
  String? get databasePath => _dbPath;

  Database get database {
    final db = _db;
    if (db == null || !db.isOpen) {
      throw const OrnaDatabaseException(
          'Orna database is not open. Call open() first.');
    }
    return db;
  }

  static Future<String> resolveDefaultPath() async {
    final dir = await getApplicationDocumentsDirectory();
    return p.join(dir.path, databaseName);
  }

  /// Opens `orna_local.db`, creating or migrating safely without resetting data.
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
      final version = targetVersion ?? OrnaDatabaseSchema.currentVersion;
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
          },
          onUpgrade: (db, oldVersion, newVersion) async {
            await _applyMigrations(db, oldVersion + 1, newVersion);
          },
        ),
      );
      return _db!;
    } catch (e) {
      throw OrnaDatabaseException('Failed to open local Orna database', e);
    }
  }

  Future<void> _applyMigrations(
      Database db, int fromVersion, int toVersion) async {
    for (var v = fromVersion; v <= toVersion; v++) {
      final statements = OrnaDatabaseSchema.migrations[v];
      if (statements == null) {
        throw OrnaDatabaseException(
            'Missing Orna migration definition for version $v');
      }
      for (final sql in statements) {
        await db.execute(sql);
      }
    }
  }

  /// Executes [action] inside an atomic SQLite transaction.
  Future<T> runInTransaction<T>(
      Future<T> Function(Transaction txn) action) async {
    final db = database;
    return db.transaction(action);
  }

  Future<void> close() async {
    final db = _db;
    if (db != null && db.isOpen) {
      await db.close();
    }
    _db = null;
  }
}