import 'package:decimal/decimal.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';

import 'piggy_database_schema.dart';

/// Exception thrown when a local Piggy SQLite operation fails.
class PiggyDatabaseException implements Exception {
  final String message;
  final Object? cause;

  const PiggyDatabaseException(this.message, [this.cause]);

  @override
  String toString() =>
      cause == null ? 'PiggyDatabaseException: $message' : 'PiggyDatabaseException: $message ($cause)';
}

/// Manages Piggy's on-device SQLite database lifecycle, migrations, and transactions.
class PiggyDatabase {
  static const String databaseName = 'piggy_local.db';

  Database? _db;
  String? _dbPath;

  PiggyDatabase();

  bool get isOpen => _db != null && _db!.isOpen;

  String? get databasePath => _dbPath;

  /// Returns the currently open [Database] or throws [PiggyDatabaseException].
  Database get database {
    final db = _db;
    if (db == null || !db.isOpen) {
      throw const PiggyDatabaseException('Database is not open. Call open() first.');
    }
    return db;
  }

  /// Resolves the default application-private database path.
  static Future<String> resolveDefaultPath() async {
    final dir = await getApplicationDocumentsDirectory();
    return p.join(dir.path, databaseName);
  }

  /// Opens the local Piggy SQLite database, creating or migrating as needed.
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
      final version = targetVersion ?? PiggyDatabaseSchema.currentVersion;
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
      throw PiggyDatabaseException('Failed to open local Piggy database', e);
    }
  }

  Future<void> _applyMigrations(Database db, int fromVersion, int toVersion) async {
    for (var v = fromVersion; v <= toVersion; v++) {
      final statements = PiggyDatabaseSchema.migrations[v];
      if (statements == null) {
        throw PiggyDatabaseException('Missing migration definition for version $v');
      }
      for (final sql in statements) {
        await db.execute(sql);
      }
    }
  }

  /// Executes [action] inside an atomic SQLite transaction.
  Future<T> runInTransaction<T>(Future<T> Function(Transaction txn) action) async {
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

  /// Formats a [Decimal] for exact TEXT storage without floating-point loss.
  static String decimalToStorage(Decimal value) => value.toString();

  /// Parses a stored monetary value ([String], [num], or [Decimal]) into [Decimal].
  static Decimal decimalFromStorage(Object? raw) {
    if (raw == null) return Decimal.zero;
    if (raw is Decimal) return raw;
    return Decimal.parse(raw.toString());
  }
}

