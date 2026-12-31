import 'package:flutter/material.dart';
import 'core/auth/auth_service.dart';
import 'core/sync/snapshot_sync_gate.dart';
import 'core/sync/sqlite_snapshot_sync.dart';
import 'core/auth/auth_state.dart';
import 'core/config/app_config.dart';
import 'features/auth/screens/login_screen.dart';
import 'orna/app/orna_module_screen.dart';
import 'orna/theme/orna_theme.dart';

import 'orna/app/orna_app.dart';
import 'orna/config/orna_config.dart';
import 'orna/data/local/orna_database.dart';
import 'orna/data/local/orna_local_repository.dart';

/// Independent Flutter entry point for Orna.
/// Launch with: `flutter run -t lib/main_orna.dart`
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  if (const bool.fromEnvironment('TESS_HOSTED_ORNA')) {
    const url=String.fromEnvironment('BACKEND_URL');
    final config=AppConfig.production();
    try {
      if (url.isEmpty || Uri.parse(url).scheme!='https' ||
          config.supabaseUrl.isEmpty || config.supabaseAnonKey.isEmpty) {
        throw StateError('Hosted configuration is incomplete.');
      }
      await AuthService.initialize(config);
      runApp(const _HostedOrnaApp());
    } catch (_) {
      runApp(const MaterialApp(home:Scaffold(body:Center(child:Text(
        'Hosted Orna requires a configured HTTPS backend and Supabase authentication.')))));
    }
    return;
  }
  final config = OrnaConfig.development(useLocalDatabase: true);
  final database = OrnaDatabase();
  await database.open();

  final repository = OrnaLocalRepository(database: database);
  await repository.seedDefaultCategories();

  final app = OrnaApp(config: config, localRepository: repository);
  if (SnapshotSyncGate.enabled) {
    runApp(MaterialApp(home: SnapshotSyncGate(database: database.database,
      localOwner: repository.userId, scope: LocalSyncScope.ornaWearHistory,
      onContinue: () => runApp(app))));
  } else {
    runApp(app);
  }
}



class _HostedOrnaApp extends StatelessWidget {
  const _HostedOrnaApp();

  @override
  Widget build(BuildContext context) {
    final auth=AuthService();
    return MaterialApp(title:'Orna',theme:OrnaTheme.lightTheme,darkTheme:OrnaTheme.darkTheme,
      home:StreamBuilder<TessAuthState>(stream:auth.authStateChanges,builder:(context,snapshot) {
        if (!auth.isAuthenticated) return LoginScreen(authService:auth);
        return Scaffold(
          appBar:AppBar(title:const Text('Orna'),actions:[
            IconButton(tooltip:'Sign out',onPressed:() async {await auth.signOut();},icon:const Icon(Icons.logout)),
          ]),
          body:OrnaModuleScreen(key:ValueKey(auth.currentUser!.id),hosted:true),
        );
      }));
  }
}

