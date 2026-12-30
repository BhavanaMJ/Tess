import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'core/auth/auth_service.dart';
import 'core/theme/theme_controller.dart';
import 'features/wardrobe/app/attire_app.dart';
import 'features/wardrobe/data/local/attire_local_data_source.dart';

/// Independent Flutter entry point for Attire.
/// Launch with: `flutter run -t lib/main_attire.dart`
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await ThemeController.instance.init();

  final isLocalDevice = !kIsWeb &&
      (defaultTargetPlatform == TargetPlatform.android ||
          defaultTargetPlatform == TargetPlatform.iOS ||
          defaultTargetPlatform == TargetPlatform.linux);
  const hosted = bool.fromEnvironment('TESS_HOSTED_ATTIRE');
  final config = hosted ? AttireConfig.production(useLocalDatabase:false)
      : AttireConfig.development(useLocalDatabase:isLocalDevice);
  if(hosted) {
    const url=String.fromEnvironment('BACKEND_URL');
    if(url.isEmpty || Uri.tryParse(url)?.scheme!='https' || config.coreConfig.supabaseUrl.isEmpty || config.coreConfig.supabaseAnonKey.isEmpty) {
      runApp(const MaterialApp(home:Scaffold(body:Center(child:Text('Hosted mode requires HTTPS and Supabase configuration.')))));
      return;
    }
  }

  AttireLocalDataSource? localDataSource;
  if (config.useLocalDatabase) {
    localDataSource = AttireLocalDataSource();
    await localDataSource.initialize();
  } else {
    try {
      await AuthService.initialize(config.coreConfig);
    } catch (e) {
      if(hosted) {
        runApp(const MaterialApp(home:Scaffold(body:Center(child:Text('Hosted authentication unavailable.')))));
        return;
      }
      debugPrint('[AttireMain] Supabase initialization warning: $e');
    }
  }

  runApp(AttireApp(config: config, localDataSource: localDataSource));
}

