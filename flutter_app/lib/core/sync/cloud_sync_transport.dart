import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

enum SyncModule { piggy, attire, orna }

class SyncTransportException implements Exception {
  final int? status;
  const SyncTransportException(this.status);
  @override
  String toString() => 'SyncTransportException(${status ?? 'network'})';
}

class SyncChange {
  final String collection;
  final String recordId;
  final String operationId;
  final int expectedRevision;
  final Map<String, dynamic> payload;
  final bool deleted;

  const SyncChange({
    required this.collection,
    required this.recordId,
    required this.operationId,
    required this.expectedRevision,
    required this.payload,
    this.deleted = false,
  });

  Map<String, dynamic> toJson() => {
        'collection': collection,
        'record_id': recordId,
        'operation_id': operationId,
        'expected_revision': expectedRevision,
        'payload': payload,
        'deleted': deleted,
      };
}

class SyncPushResult {
  final bool conflict;
  final Map<String, dynamic>? record;
  const SyncPushResult({required this.conflict, required this.record});
}

class SyncPage {
  final int nextCursor;
  final List<Map<String, dynamic>> records;
  const SyncPage(this.nextCursor, this.records);
}

/// Transport only: no implicit import, mutation or sync activation.
/// Callers must persist the operation ID and expected revision before sending,
/// apply incoming records transactionally, and advance the cursor only after
/// commit. A 409 is a conflict, never an acknowledgment of a local mutation.
class CloudSyncTransport {
  final Uri baseUri;
  final http.Client client;
  final Future<String?> Function() tokenProvider;
  final Duration timeout;

  CloudSyncTransport({
    required this.baseUri,
    required this.client,
    required this.tokenProvider,
    this.timeout = const Duration(seconds: 90),
  }) {
    if (baseUri.scheme != 'https' ||
        baseUri.host.isEmpty ||
        baseUri.userInfo.isNotEmpty ||
        baseUri.hasQuery ||
        baseUri.hasFragment ||
        (baseUri.path.isNotEmpty && baseUri.path != '/')) {
      throw ArgumentError('Expected an explicit HTTPS sync origin.');
    }
  }

  Future<http.Response> _send(String method, SyncModule module, String action,
      {Map<String, String>? query, Map<String, dynamic>? body}) async {
    final token = await tokenProvider();
    if (token == null || token.isEmpty) {
      throw const SyncTransportException(401);
    }
    final request = http.Request(
      method,
      baseUri.replace(
        path: '/api/v1/sync/${module.name}/$action',
        queryParameters: query,
      ),
    )
      ..followRedirects = false
      ..headers['Authorization'] = 'Bearer $token'
      ..headers['Accept'] = 'application/json';
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    try {
      return await (() async {
        final response = await client.send(request);
        return http.Response.fromStream(response);
      })().timeout(timeout);
    } on TimeoutException {
      throw const SyncTransportException(null);
    } on http.ClientException {
      throw const SyncTransportException(null);
    }
  }

  Map<String, dynamic> _object(http.Response response) {
    try {
      final value = jsonDecode(response.body);
      if (value is Map<String, dynamic>) return value;
    } on FormatException {
      // Never emit the body, which may contain private data.
    }
    throw const SyncTransportException(502);
  }

  Future<SyncPushResult> push(SyncModule module, SyncChange change) async {
    final response = await _send('POST', module, 'push', body: change.toJson());
    if (response.statusCode != 200 && response.statusCode != 409) {
      throw SyncTransportException(response.statusCode);
    }
    final data = _object(response);
    final conflict = response.statusCode == 409;
    if (data['status'] != (conflict ? 'conflict' : 'accepted')) {
      throw const SyncTransportException(502);
    }
    final record = data['record'];
    if ((record == null && !conflict) ||
        (record != null && (record is! Map<String, dynamic> ||
            record['module'] != module.name ||
            record['record_id'] != change.recordId ||
            record['collection'] != change.collection ||
            record['revision'] is! int))) {
      throw const SyncTransportException(502);
    }
    return SyncPushResult(
      conflict: conflict,
      record: record as Map<String, dynamic>?,
    );
  }

  Future<SyncPage> pull(SyncModule module, int after, {int limit = 100}) async {
    if (after < 0 || limit < 1 || limit > 200) throw ArgumentError('Invalid cursor or limit.');
    final response = await _send('GET', module, 'pull',
        query: {'after': '$after', 'limit': '$limit'});
    if (response.statusCode != 200) throw SyncTransportException(response.statusCode);
    final data = _object(response);
    final cursor = data['next_cursor'];
    final rows = data['records'];
    if (cursor is! int || cursor < after || rows is! List || rows.length > limit) {
      throw const SyncTransportException(502);
    }
    final records = <Map<String, dynamic>>[];
    var previous = after;
    for (final row in rows) {
      if (row is! Map<String, dynamic> ||
          row['module'] != module.name ||
          row['revision'] is! int ||
          (row['revision'] as int) <= previous ||
          row['record_id'] is! String ||
          row['collection'] is! String ||
          row['payload'] is! Map<String, dynamic> ||
          row['deleted'] is! bool) {
        throw const SyncTransportException(502);
      }
      records.add(row);
      previous = row['revision'] as int;
    }
    if (cursor != previous) throw const SyncTransportException(502);
    return SyncPage(cursor, records);
  }
}
