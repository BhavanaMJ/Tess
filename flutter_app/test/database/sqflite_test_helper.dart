import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// Initializes `sqflite_common_ffi` for headless unit and database tests.
///
/// Safe to call multiple times across test suites.
void initSqfliteFfiForTests() {
  sqfliteFfiInit();
  databaseFactory = databaseFactoryFfi;
}

/// Opens an isolated in-memory SQLite database for testing schemas,
/// migrations, CRUD operations, and constraint/error handling.
Future<Database> openInMemoryTestDatabase({
  int version = 1,
  OnDatabaseCreateFn? onCreate,
  OnDatabaseVersionChangeFn? onUpgrade,
}) async {
  initSqfliteFfiForTests();
  return databaseFactoryFfi.openDatabase(
    inMemoryDatabasePath,
    options: OpenDatabaseOptions(
      version: version,
      onCreate: onCreate,
      onUpgrade: onUpgrade,
    ),
  );
}
