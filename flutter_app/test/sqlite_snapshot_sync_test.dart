import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/core/sync/cloud_sync_transport.dart';
import 'package:tess/core/sync/sqlite_snapshot_sync.dart';
import 'package:tess/piggy/data/local/piggy_database_schema.dart';
import 'package:tess/orna/data/local/orna_database_schema.dart';

class _Cloud extends CloudSyncTransport {
  _Cloud() : super(baseUri: Uri.parse('https://test.invalid'),
    client: http.Client(), tokenProvider: () async => 'test');
  Map<String, dynamic>? record;
  final accepted = <String, Map<String, dynamic>>{};
  bool loseResponse = false;
  int pushes = 0;

  @override
  Future<SyncPage> pull(SyncModule module, int after, {int limit = 100}) async {
    final r = record;
    return r != null && r['revision'] as int > after
      ? SyncPage(r['revision'] as int, [r]) : SyncPage(after, []);
  }

  @override
  Future<SyncPushResult> push(SyncModule module, SyncChange change) async {
    pushes++;
    if (accepted.containsKey(change.operationId)) {
      return SyncPushResult(conflict: false, record: accepted[change.operationId]);
    }
    if (change.expectedRevision != (record?['revision'] ?? 0)) {
      return SyncPushResult(conflict: true, record: record);
    }
    record = {'module': module.name, 'collection': change.collection,
      'record_id': change.recordId, 'revision': change.expectedRevision + 1,
      'payload': change.payload, 'deleted': false};
    accepted[change.operationId] = record!;
    if (loseResponse) {
      loseResponse = false;
      throw const SyncTransportException(null);
    }
    return SyncPushResult(conflict: false, record: record);
  }
}

Future<Database> _database(LocalSyncScope scope) async {
  final db = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath, options: OpenDatabaseOptions(singleInstance: false));
  final migrations = scope == LocalSyncScope.piggyJournal
      ? PiggyDatabaseSchema.migrations : OrnaDatabaseSchema.migrations;
  final statement = migrations.values.expand((x) => x).firstWhere(
      (sql) => sql.contains('CREATE TABLE IF NOT EXISTS ${scope.table} ('));
  await db.execute(statement);
  return db;
}

SqliteSnapshotSync _sync(Database db, _Cloud cloud, LocalSyncScope scope,
    {String owner = 'local-user', String cloudOwner = 'account-a'}) =>
    SqliteSnapshotSync(database: db, scope: scope, localOwner: owner,
      cloudOwner: cloudOwner, transport: cloud);

Map<String, Object?> _journal(String id, String title, {String owner = 'local-user'}) =>
    {'id': id, 'user_id': owner, 'title': title, 'body': 'private',
      'entry_date': '2026-12-31', 'created_at': '2026-12-31',
      'updated_at': '2026-12-31'};

void main() {
  sqfliteFfiInit();
  const scope = LocalSyncScope.piggyJournal;
  test('journal round trips, updates and deletion; other owner excluded', () async {
    final a = await _database(scope), b = await _database(scope);
    final cloud = _Cloud();
    addTearDown(() async { await a.close(); await b.close(); cloud.client.close(); });
    await a.insert(scope.table, _journal('one', 'first'));
    await a.insert(scope.table, _journal('private', 'other owner', owner: 'other-user'));
    final sa = _sync(a, cloud, scope), sb = _sync(b, cloud, scope);
    expect(await sa.sync(), LocalSyncOutcome.uploaded);
    expect(await sb.sync(), LocalSyncOutcome.downloaded);
    expect((await b.query(scope.table)).single['title'], 'first');
    await b.update(scope.table, {'title': 'edited'});
    expect(await sb.sync(), LocalSyncOutcome.uploaded);
    expect(await sa.sync(), LocalSyncOutcome.downloaded);
    expect((await a.query(scope.table, where: 'id = ?', whereArgs: ['one'])).single['title'], 'edited');
    await b.delete(scope.table);
    await sb.sync();
    expect(await sa.sync(), LocalSyncOutcome.downloaded);
    expect((await a.query(scope.table)).single['id'], 'private');
  });

  test('retry same durable operation after lost reply; no duplicate revision', () async {
    final a = await _database(scope);
    final cloud = _Cloud()..loseResponse = true;
    addTearDown(() async { await a.close(); cloud.client.close(); });
    await a.insert(scope.table, _journal('one', 'first'));
    await expectLater(_sync(a, cloud, scope).sync(), throwsA(isA<SyncTransportException>()));
    await _sync(a, cloud, scope).sync();
    expect(cloud.accepted.length, 1);
    expect(cloud.pushes, 2);
    expect(cloud.record!['revision'], 1);
  });

  test('concurrent updates and different account fail closed', () async {
    final a = await _database(scope), b = await _database(scope);
    final cloud = _Cloud();
    addTearDown(() async { await a.close(); await b.close(); cloud.client.close(); });
    await a.insert(scope.table, _journal('one', 'base'));
    await _sync(a, cloud, scope).sync();
    await _sync(b, cloud, scope).sync();
    await a.update(scope.table, {'title': 'A'});
    await b.update(scope.table, {'title': 'B'});
    await _sync(a, cloud, scope).sync();
    await expectLater(_sync(b, cloud, scope).sync(), throwsA(isA<LocalSyncBlocked>()));
    expect((await b.query(scope.table)).single['title'], 'B');
    await expectLater(_sync(a, cloud, scope, cloudOwner: 'wrong').sync(),
      throwsA(isA<LocalSyncBlocked>()));
  });

  test('Orna composite identity and history persists on second database', () async {
    const wear = LocalSyncScope.ornaWearHistory;
    final a = await _database(wear), b = await _database(wear);
    final cloud = _Cloud();
    addTearDown(() async { await a.close(); await b.close(); cloud.client.close(); });
    for (final item in ['earrings', 'ring']) {
      await a.insert(wear.table, {'event_id': 'event', 'item_id': item,
        'user_id': 'local-user', 'item_name': item, 'worn_at': '2026-12-31',
        'created_at': '2026-12-31'});
    }
    expect(await _sync(a, cloud, wear).sync(), LocalSyncOutcome.uploaded);
    expect(await _sync(b, cloud, wear, owner: 'tess-authenticated-owner').sync(), LocalSyncOutcome.downloaded);
    final rows = await b.query(wear.table);
    expect(rows.length, 2);
    expect(rows.every((r) => r['user_id'] == 'tess-authenticated-owner'), isTrue);
  });

  test('oversize local aggregate is rejected before network write', () async {
    final a = await _database(scope);
    final cloud = _Cloud();
    addTearDown(() async { await a.close(); cloud.client.close(); });
    await a.insert(scope.table, {..._journal('one', 'large'), 'body': List.filled(50000,'x').join()});
    await expectLater(_sync(a, cloud, scope).sync(), throwsA(isA<LocalSyncBlocked>()));
    expect(cloud.pushes, 0);
    expect((await a.query(scope.table)).length, 1);
  });
}
