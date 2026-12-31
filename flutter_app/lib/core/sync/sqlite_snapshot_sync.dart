import 'dart:convert';
import 'dart:math';

import 'package:sqflite/sqflite.dart';

import 'cloud_sync_transport.dart';

/// Explicitly opt-in, bounded aggregate synchronization. Each approved table
/// is one atomic cloud record, so there is no partly uploaded aggregate.
enum LocalSyncScope {
  piggyJournal(SyncModule.piggy, 'piggy_journal_entries', ['id']),
  ornaWearHistory(SyncModule.orna, 'orna_wear_events', ['event_id', 'item_id']);

  const LocalSyncScope(this.module, this.table, this.keys);
  final SyncModule module;
  final String table;
  final List<String> keys;
}

enum LocalSyncOutcome { unchanged, uploaded, downloaded }

class LocalSyncBlocked implements Exception {
  final String reason;
  const LocalSyncBlocked(this.reason);
  @override
  String toString() => 'LocalSyncBlocked: $reason';
}

/// No background calls, implicit account linking, last-write-wins, or
/// partial-table publication. Call only after the owner explicitly authorizes
/// sharing this scope with the authenticated account. The transport must be
/// bound to that account for its entire lifetime.
class SqliteSnapshotSync {
  SqliteSnapshotSync({
    required this.database,
    required this.scope,
    required this.localOwner,
    required this.cloudOwner,
    required this.transport,
  }) {
    if (localOwner.isEmpty || cloudOwner.isEmpty) {
      throw ArgumentError('Explicit local and cloud owner required.');
    }
  }

  final Database database;
  final LocalSyncScope scope;
  final String localOwner;
  final String cloudOwner;
  final CloudSyncTransport transport;
  static const _state = 'tess_snapshot_sync_state_v1';
  static const _record = 'snapshot-v1';
  static const _maxBytes = 48000;
  bool _running = false;

  static String _uuid() {
    final random = Random.secure();
    final bytes = List.generate(16, (_) => random.nextInt(256));
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    final s = bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
    return '${s.substring(0, 8)}-${s.substring(8, 12)}-${s.substring(12, 16)}-${s.substring(16, 20)}-${s.substring(20)}';
  }

  Future<List<String>> _columns(DatabaseExecutor db) async {
    final info = await db.rawQuery('PRAGMA table_info(${scope.table})');
    final cols = info.map((c) => c['name'] as String).toList()..sort();
    if (!cols.contains('user_id') || !scope.keys.every(cols.contains)) {
      throw const LocalSyncBlocked('Unsupported local schema.');
    }
    return cols.where((c) => c != 'user_id').toList();
  }

  String _encode(List<Map<String, Object?>> rows) {
    final sorted = rows.map((row) {
      final keys = row.keys.toList()..sort();
      return {for (final k in keys) k: row[k]};
    }).toList()
      ..sort((a, b) => jsonEncode(scope.keys.map((k) => a[k]).toList())
          .compareTo(jsonEncode(scope.keys.map((k) => b[k]).toList())));
    final result = jsonEncode(sorted);
    if (utf8.encode(result).length > _maxBytes) {
      throw const LocalSyncBlocked('Scope exceeds safe snapshot limit.');
    }
    return result;
  }

  Future<String> _local(DatabaseExecutor db) async {
    final columns = await _columns(db);
    final rows = await db.query(scope.table, columns: columns,
        where: 'user_id = ?', whereArgs: [localOwner]);
    return _encode(rows);
  }

  Future<Map<String, Object?>> _load(Transaction tx) async {
    await tx.execute('''CREATE TABLE IF NOT EXISTS $_state (
      scope TEXT PRIMARY KEY, local_owner TEXT NOT NULL,
      cloud_owner TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0,
      baseline TEXT, pending_id TEXT, pending_payload TEXT
    )''');
    await tx.insert(_state, {
      'scope': scope.table, 'local_owner': localOwner, 'cloud_owner': cloudOwner,
    }, conflictAlgorithm: ConflictAlgorithm.ignore);
    final row = (await tx.query(_state, where: 'scope = ?',
        whereArgs: [scope.table])).single;
    if (row['local_owner'] != localOwner || row['cloud_owner'] != cloudOwner) {
      throw const LocalSyncBlocked('Database is bound to a different account.');
    }
    return row;
  }

  Future<void> _save(Transaction tx, Map<String, Object?> changes) async {
    await tx.update(_state, changes, where: 'scope = ?', whereArgs: [scope.table]);
  }

  Future<String> _decode(DatabaseExecutor db, Map<String, dynamic> record) async {
    final payload = record['payload'];
    if (record['deleted'] != false || payload is! Map ||
        payload['schema'] != 1 || payload['rows'] is! List) {
      throw const LocalSyncBlocked('Unsupported remote snapshot.');
    }
    final columns = await _columns(db);
    final rows = <Map<String, Object?>>[];
    final seen = <String>{};
    for (final raw in payload['rows'] as List) {
      if (raw is! Map<String, dynamic> ||
          raw.length != columns.length || !columns.every(raw.containsKey) ||
          raw.values.any((v) => v != null && v is! String && v is! num)) {
        throw const LocalSyncBlocked('Remote row schema differs.');
      }
      if (scope.keys.any((key) => raw[key] is! String || (raw[key] as String).isEmpty) ||
          !seen.add(jsonEncode(scope.keys.map((key) => raw[key]).toList()))) {
        throw const LocalSyncBlocked('Invalid remote row identity.');
      }
      rows.add(Map<String, Object?>.from(raw));
    }
    return _encode(rows);
  }

  Future<Map<String, dynamic>?> _remote() async {
    var cursor = 0;
    Map<String, dynamic>? match;
    for (var i = 0; i < 100; i++) {
      final page = await transport.pull(scope.module, cursor, limit: 200);
      for (final row in page.records) {
        if (row['collection'] == scope.table && row['record_id'] == _record) {
          match = row;
        }
      }
      if (page.records.length < 200) return match;
      cursor = page.nextCursor;
    }
    throw const LocalSyncBlocked('Remote scan limit exceeded.');
  }

  Future<void> _send(Map<String, Object?> state) async {
    final content = state['pending_payload'] as String;
    final result = await transport.push(scope.module, SyncChange(
      collection: scope.table, recordId: _record,
      operationId: state['pending_id'] as String,
      expectedRevision: state['revision'] as int,
      payload: {'schema': 1, 'rows': jsonDecode(content)},
    ));
    if (result.conflict) {
      throw const LocalSyncBlocked('Concurrent edit: keep both devices unchanged.');
    }
    await database.transaction((tx) async {
      final current = await _load(tx);
      if (current['pending_id'] != state['pending_id']) {
        throw const LocalSyncBlocked('Another sync changed the pending operation.');
      }
      final record = result.record!;
      final revision = record['revision'] as int;
      if (revision <= (state['revision'] as int) ||
          await _decode(tx, record) != content) {
        throw const LocalSyncBlocked('Invalid cloud acknowledgment.');
      }
      await _save(tx, {'revision': revision, 'baseline': content,
        'pending_id': null, 'pending_payload': null});
    });
  }

  Future<LocalSyncOutcome> sync() async {
    if (_running) throw const LocalSyncBlocked('Sync already running.');
    _running = true;
    try {
      var state = await database.transaction(_load);
      // Persisted operation survives process death or a lost HTTP response.
      if (state['pending_id'] != null) {
        await _send(state);
        state = await database.transaction(_load);
      }
      final remote = await _remote();
      final revision = remote == null ? 0 : remote['revision'] as int;
      final decision = await database.transaction((tx) async {
        final current = await _load(tx);
        if (current['revision'] != state['revision'] || current['pending_id'] != null) {
          throw const LocalSyncBlocked('Another sync has run.');
        }
        final local = await _local(tx);
        final old = current['baseline'] as String?;
        final remoteData = remote == null ? '[]' : await _decode(tx, remote);
        if (revision < (current['revision'] as int)) {
          throw const LocalSyncBlocked('Cloud history is missing.');
        }
        if (local == remoteData) {
          await _save(tx, {'baseline': local, 'revision': revision});
          return LocalSyncOutcome.unchanged;
        }
        final localChanged = old == null ? local != '[]' : local != old;
        final remoteChanged = old == null ? remoteData != '[]' :
            revision != current['revision'] || remoteData != old;
        if (localChanged && remoteChanged) {
          throw const LocalSyncBlocked('Both devices changed. No data overwritten.');
        }
        if (remoteChanged) {
          // No foreign-key dependent tables are included in this pilot.
          await tx.delete(scope.table, where: 'user_id = ?', whereArgs: [localOwner]);
          for (final row in jsonDecode(remoteData) as List) {
            await tx.insert(scope.table, {
              ...Map<String, Object?>.from(row as Map), 'user_id': localOwner,
            });
          }
          await _save(tx, {'baseline': remoteData, 'revision': revision});
          return LocalSyncOutcome.downloaded;
        }
        if (!localChanged) {
          throw const LocalSyncBlocked('Unexpected divergent snapshot.');
        }
        await _save(tx, {'pending_id': _uuid(), 'pending_payload': local,
          'revision': revision});
        return LocalSyncOutcome.uploaded;
      });
      if (decision == LocalSyncOutcome.uploaded) {
        await _send(await database.transaction(_load));
      }
      return decision;
    } finally {
      _running = false;
    }
  }
}
