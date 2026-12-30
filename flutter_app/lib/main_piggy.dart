import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'core/auth/auth_service.dart';
import 'piggy/app/piggy_app.dart';
import 'piggy/config/piggy_config.dart';
import 'piggy/data/datasources/local_piggy_data_source.dart';
import 'piggy/data/local/piggy_local_ledger_repository.dart';
import 'piggy/theme/piggy_theme_controller.dart';

/// Independent Flutter entry point for Piggy.
/// Launch with: `flutter run -t lib/main_piggy.dart`
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await PiggyThemeController.instance.init();

  final isAndroidLocal = !kIsWeb && defaultTargetPlatform == TargetPlatform.android;
  const hosted = bool.fromEnvironment('TESS_HOSTED_PIGGY');
  final config = hosted ? PiggyConfig.production(useLocalDatabase:false)
      : PiggyConfig.development(useLocalDatabase:isAndroidLocal);
  if(hosted) {
    const url=String.fromEnvironment('BACKEND_URL');
    if(url.isEmpty || Uri.tryParse(url)?.scheme!='https' || config.coreConfig.supabaseUrl.isEmpty || config.coreConfig.supabaseAnonKey.isEmpty) {
      runApp(const MaterialApp(home:Scaffold(body:Center(child:Text('Hosted mode requires HTTPS and Supabase configuration.')))));
      return;
    }
  }

  PiggyLocalLedgerRepository? localRepository;
  if (config.useLocalDatabase) {
    final localDataSource = LocalPiggyDataSource();
    await localDataSource.initialize();
    localRepository = PiggyLocalLedgerRepository(localDataSource);
  } else {
    try {
      await AuthService.initialize(config.coreConfig);
    } catch (e) {
      if(hosted) {
        runApp(const MaterialApp(home:Scaffold(body:Center(child:Text('Hosted authentication unavailable.')))));
        return;
      }
      debugPrint('[PiggyMain] Supabase initialization warning: $e');
    }
  }

  runApp(PiggyApp(config: config, localRepository: localRepository));
}


