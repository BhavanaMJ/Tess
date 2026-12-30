import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import '../lib/core/sync/cloud_sync_transport.dart';

void main() {
  CloudSyncTransport transport(http.Client client, {String? token = 'example.jwt.token'}) =>
      CloudSyncTransport(baseUri: Uri.parse('https://tess.example'),
          client: client, tokenProvider: () async => token);
  final change = SyncChange(collection: 'transactions', recordId: 'r1',
      operationId: 'a5f8a36e-a4cb-49e5-8f78-67aa06bee9bd',
      expectedRevision: 0, payload: {'amount':'2.00'});
  final record = {'module':'piggy','collection':'transactions','record_id':'r1',
      'revision':1,'payload':{'amount':'2.00'},'deleted':false};
  test('stable operation ID and authorization, conflict is visible', () async {
    final c = transport(MockClient((req) async {
      expect(req.headers['authorization'], 'Bearer example.jwt.token');
      expect(req.url.path, '/api/v1/sync/piggy/push');
      expect(jsonDecode(req.body)['operation_id'], change.operationId);
      return http.Response(jsonEncode({'status':'conflict','record':record}),409);
    }));
    expect((await c.push(SyncModule.piggy,change)).conflict,true);
  });
  test('pull requires correct cursor and module', () async {
    final c = transport(MockClient((_) async => http.Response(jsonEncode({
      'records':[record],'next_cursor':1}),200)));
    final page = await c.pull(SyncModule.piggy,0);
    expect(page.nextCursor,1);
    await expectLater(c.pull(SyncModule.orna,0),throwsA(isA<SyncTransportException>()));
  });
  test('no token means no HTTP request', () async {
    final c = transport(MockClient((_) async => throw StateError('unexpected request')),token:null);
    await expectLater(c.pull(SyncModule.piggy,0),throwsA(isA<SyncTransportException>()));
  });
  test('server failure does not acknowledge operation', () async {
    final c = transport(MockClient((_) async => http.Response('unavailable',503)));
    await expectLater(c.push(SyncModule.piggy,change),throwsA(isA<SyncTransportException>()));
  });
}
