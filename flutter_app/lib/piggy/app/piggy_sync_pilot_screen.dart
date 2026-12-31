import 'package:flutter/material.dart';

import '../../core/auth/auth_service.dart';
import '../../core/auth/auth_state.dart';
import '../../core/sync/snapshot_sync_gate.dart';
import '../../core/sync/sqlite_snapshot_sync.dart';
import '../data/datasources/local_piggy_data_source.dart';
import '../data/local/piggy_database.dart';
import '../data/local/piggy_local_ledger_repository.dart';
import 'piggy_shell_screen.dart';

/// TESS-only experimental local workspace. Separate per authenticated account;
/// it must never replace the production hosted Piggy data source.
class PiggySyncPilotScreen extends StatefulWidget {
  const PiggySyncPilotScreen({super.key});

  @override
  State<PiggySyncPilotScreen> createState() => _PiggySyncPilotScreenState();
}

class _PiggySyncPilotScreenState extends State<PiggySyncPilotScreen> {
  final _auth = AuthService();
  late final String? _owner = _auth.currentUser?.id;
  late final Future<LocalPiggyDataSource> _opening;
  bool _continued = false;

  @override
  void initState() {
    super.initState();
    _opening = _open();
  }

  Future<LocalPiggyDataSource> _open() async {
    final owner = _owner;
    if (owner == null || !RegExp(r'^[0-9a-fA-F-]{36}$').hasMatch(owner)) {
      throw StateError('Authenticated account is required.');
    }
    final path = await PiggyDatabase.resolveDefaultPath();
    final source = LocalPiggyDataSource(overridePath: '$path.pilot.$owner');
    await source.initialize();
    return source;
  }

  @override
  void dispose() {
    _opening.then<void>((source) => source.close(), onError: (Object _) {});
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return StreamBuilder<TessAuthState>(stream: _auth.authStateChanges,
      builder: (context, authState) {
        if (_owner == null || _auth.currentUser?.id != _owner) {
          return const Scaffold(body: Center(child: Text('Sign in and reopen the pilot.')));
        }
        return FutureBuilder<LocalPiggyDataSource>(future: _opening,
          builder: (context, snapshot) {
            if (snapshot.hasError) {
              return const Scaffold(body: Center(child: Text('Pilot storage unavailable.')));
            }
            final source = snapshot.data;
            if (source == null) {
              return const Scaffold(body: Center(child: CircularProgressIndicator()));
            }
            if (!_continued) {
              return SnapshotSyncGate(database: source.db,
                localOwner: PiggyLocalLedgerRepository.defaultUserId,
                scope: LocalSyncScope.piggyJournal, existingAuth: _auth,
                expectedCloudOwner: _owner,
                onContinue: () => setState(() => _continued = true));
            }
            return Scaffold(appBar: AppBar(title: const Text('Piggy · Pilot only')),
              body: PiggyShellScreen(localRepository: PiggyLocalLedgerRepository(source)));
          });
      });
  }
}
