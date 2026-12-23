import 'package:sqflite/sqflite.dart';

import '../local/piggy_database.dart';
import 'piggy_data_source.dart';

/// On-device SQLite implementation of [PiggyDataSource] for Android-first offline persistence.
///
/// Milestone 1 establishes the database foundation, schema migrations,
/// transaction boundaries, and integrity checks. Feature-specific domain
/// operations will be added in subsequent milestones.
class LocalPiggyDataSource implements PiggyDataSource {
  final PiggyDatabase _piggyDatabase;
  final String? _overridePath;
  final DatabaseFactory? _factory;

  LocalPiggyDataSource({
    PiggyDatabase? piggyDatabase,
    String? overridePath,
    DatabaseFactory? factory,
  })  : _piggyDatabase = piggyDatabase ?? PiggyDatabase(),
        _overridePath = overridePath,
        _factory = factory;

  @override
  String get sourceName => 'local_sqlite';

  @override
  bool get isReady => _piggyDatabase.isOpen;

  PiggyDatabase get piggyDatabase => _piggyDatabase;

  Database get db => _piggyDatabase.database;

  @override
  Future<void> initialize() async {
    await _piggyDatabase.open(
      overridePath: _overridePath,
      factory: _factory,
    );
  }

  @override
  Future<void> close() async {
    await _piggyDatabase.close();
  }

  /// Executes [action] inside an atomic SQLite transaction.
  Future<T> runInTransaction<T>(Future<T> Function(Transaction txn) action) {
    return _piggyDatabase.runInTransaction(action);
  }

  /// Returns the list of user tables currently present in the local database.
  Future<List<String>> listTables() async {
    final rows = await db.rawQuery(
      "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name",
    );
    return rows.map((r) => r['name'] as String).toList();
  }
}

