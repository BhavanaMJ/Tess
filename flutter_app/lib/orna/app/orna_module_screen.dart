import 'package:flutter/material.dart';
import '../../core/auth/auth_service.dart';
import '../../core/auth/auth_state.dart';
import '../../core/sync/snapshot_sync_gate.dart';
import '../../core/sync/sqlite_snapshot_sync.dart';
import '../../core/config/app_config.dart';
import '../data/remote/orna_hosted_repository.dart';
import '../data/local/orna_database.dart';
import '../data/local/orna_local_repository.dart';
import '../theme/orna_theme.dart';
import 'orna_shell_screen.dart';

/// TESS launcher for the Orna catalogue. The sandbox is explicitly local
/// until the authenticated shared-backend sync contract is connected.
class OrnaModuleScreen extends StatefulWidget {
  final bool hosted;
  const OrnaModuleScreen({super.key, this.hosted = const bool.fromEnvironment('TESS_HOSTED_ORNA')});

  @override
  State<OrnaModuleScreen> createState() => _OrnaModuleScreenState();
}

class _OrnaModuleScreenState extends State<OrnaModuleScreen> {
  final _database = OrnaDatabase();
  late Future<OrnaLocalRepository> _opening;
  bool _pilotContinued = false;

  @override
  void initState() {
    super.initState();
    _opening = _open();
  }

  Future<OrnaLocalRepository> _open() async {
    final user = AuthService().currentUser;
    if (user == null) throw StateError('Sign in to open your Orna catalogue.');
    if (widget.hosted) {
      const url = String.fromEnvironment('BACKEND_URL');
      if (url.isEmpty) throw StateError('Hosted Orna requires BACKEND_URL.');
      return OrnaHostedRepository(auth:AuthService(),config:AppConfig.production());
    }
    await _database.open();
    final repository = OrnaLocalRepository(database: _database, userId: user.id);
    await repository.seedDefaultCategories();
    return repository;
  }

  @override
  void dispose() {
    _opening.then<void>((repository) async {
      if (repository is OrnaHostedRepository) {
        await repository.closeHosted();
      } else {
        await _database.close();
      }
    }, onError: (Object _) async { await _database.close(); });
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Theme(
      data: Theme.of(context).brightness == Brightness.dark ? OrnaTheme.darkTheme : OrnaTheme.lightTheme,
      child: Scaffold(
        appBar: AppBar(title: Text(widget.hosted ? 'Orna · Hosted catalogue' : 'Orna · Local catalogue')),
        body: FutureBuilder<OrnaLocalRepository>(
          future: _opening,
          builder: (context, snapshot) {
            if (snapshot.hasError) {
              return Center(child: Column(mainAxisSize: MainAxisSize.min, children: [
                Text(widget.hosted ? 'Hosted Orna is unavailable. Check your session and backend configuration.' : 'Orna storage unavailable.'),
                TextButton(onPressed: () => setState(() => _opening = _open()), child: const Text('Retry')),
              ]));
            }
            if (!snapshot.hasData) return const Center(child: CircularProgressIndicator());
            final repo = snapshot.data!;
            if (!widget.hosted && SnapshotSyncGate.enabled) {
              final auth = AuthService();
              return StreamBuilder<TessAuthState>(stream: auth.authStateChanges,
                builder: (context, state) {
                  if (auth.currentUser?.id != repo.userId) {
                    return const Center(child: Text('Account changed. Reopen Orna.'));
                  }
                  if (!_pilotContinued) {
                    return SnapshotSyncGate(database: _database.database,
                      scope: LocalSyncScope.ornaWearHistory, localOwner: repo.userId,
                      existingAuth: auth, expectedCloudOwner: repo.userId,
                      onContinue: () => setState(() => _pilotContinued = true));
                  }
                  return OrnaShellScreen(localRepository: repo);
                });
            }
            return OrnaShellScreen(localRepository: repo);
          },
        ),
      ),
    );
  }
}

