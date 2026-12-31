import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:sqflite/sqflite.dart';

import '../auth/auth_service.dart';
import '../auth/auth_state.dart';
import '../config/app_config.dart';
import '../../features/auth/screens/login_screen.dart';
import 'cloud_sync_transport.dart';
import 'sqlite_snapshot_sync.dart';

/// Experimental, before module controllers load their caches. Normal builds
/// never show this gate or initialize cloud authentication for local mode.
class SnapshotSyncGate extends StatefulWidget {
  const SnapshotSyncGate({super.key, required this.database,
    required this.localOwner, required this.scope, required this.onContinue,
    this.existingAuth, this.expectedCloudOwner});

  final Database database;
  final String localOwner;
  final LocalSyncScope scope;
  final VoidCallback onContinue;
  final AuthService? existingAuth;
  final String? expectedCloudOwner;

  static const enabled = bool.fromEnvironment('TESS_SNAPSHOT_SYNC_PILOT');

  @override
  State<SnapshotSyncGate> createState() => _SnapshotSyncGateState();
}

class _SnapshotSyncGateState extends State<SnapshotSyncGate> {
  AuthService? _auth;
  bool _busy = false;
  String _status = '';
  static const _origin = String.fromEnvironment('TESS_SYNC_URL');

  @override
  void initState() {
    super.initState();
    _auth = widget.existingAuth;
  }

  Future<void> _connect() async {
    setState(() => _busy = true);
    try {
      final config = AppConfig.production();
      final uri = Uri.tryParse(_origin);
      if (uri?.scheme != 'https' || config.supabaseUrl.isEmpty ||
          config.supabaseAnonKey.isEmpty) {
        throw StateError('Missing pilot configuration');
      }
      await AuthService.initialize(config);
      if (mounted) setState(() => _auth = AuthService());
    } catch (_) {
      if (mounted) setState(() => _status = 'Cloud unavailable. Continue offline.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _sync() async {
    final auth = _auth!;
    final account = auth.currentUser?.id;
    if (account == null || (widget.expectedCloudOwner != null && account != widget.expectedCloudOwner)) {
      setState(() => _status = 'Account changed. Close the module and sign in again.');
      return;
    }
    final approved = await showDialog<bool>(context: context, builder: (ctx) =>
      AlertDialog(title: const Text('Sync this local data?'),
        content: const Text('This shares only the named pilot scope with the signed-in account. '
          'Conflicting changes stop synchronization; other module data and photos are not synced.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          TextButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Sync')),
        ]));
    if (approved != true || !mounted || _busy) return;
    setState(() { _busy = true; _status = 'Synchronizing…'; });
    final client = http.Client();
    try {
      final transport = CloudSyncTransport(baseUri: Uri.parse(_origin),
        client: client, tokenProvider: () async {
          if (auth.currentUser?.id != account) return null;
          final token = await auth.getAccessToken();
          return auth.currentUser?.id == account ? token : null;
        });
      final result = await SqliteSnapshotSync(database: widget.database,
        scope: widget.scope, localOwner: widget.localOwner,
        cloudOwner: account, transport: transport).sync();
      if (mounted) setState(() => _status = 'Sync result: ${result.name}.');
    } on LocalSyncBlocked catch (e) {
      if (mounted) setState(() => _status = e.reason);
    } catch (_) {
      if (mounted) setState(() => _status = 'Sync failed. Local data retained; retry when online.');
    } finally {
      client.close();
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = _auth;
    Widget panel() => Column(mainAxisSize: MainAxisSize.min, children: [
      Text(widget.scope == LocalSyncScope.piggyJournal
          ? 'Piggy journal sync pilot' : 'Orna wear history sync pilot',
        style: Theme.of(context).textTheme.titleLarge),
      const SizedBox(height: 12),
      const Text('Optional. Other records and media remain local.'),
      if (auth?.isAuthenticated == true) ...[
        Text('Account: ${auth!.currentUser?.email ?? auth.currentUser?.id ?? 'Unknown'}'),
        FilledButton(onPressed: _busy ? null : _sync, child: const Text('Sync now')),
      ] else if (auth == null)
        FilledButton(onPressed: _busy ? null : _connect, child: const Text('Connect account')),
      if (_status.isNotEmpty) Text(_status),
      TextButton(onPressed: _busy ? null : widget.onContinue,
        child: const Text('Open app offline')),
    ]);
    return PopScope(canPop: !_busy, child: Scaffold(
      appBar: AppBar(title: const Text('Optional cloud sync')),
      body: auth == null ? Center(child: Padding(padding: const EdgeInsets.all(24), child: panel()))
        : StreamBuilder<TessAuthState>(stream: auth.authStateChanges,
            builder: (context, snapshot) => auth.isAuthenticated
              ? Center(child: Padding(padding: const EdgeInsets.all(24), child: panel()))
              : Column(children: [
                  Expanded(child: LoginScreen(authService: auth)),
                  SafeArea(top: false, child: TextButton(
                    onPressed: _busy ? null : widget.onContinue,
                    child: const Text('Open app offline'))),
                ])),
    ));
  }
}
