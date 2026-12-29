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
  final config = AttireConfig.development(useLocalDatabase: isLocalDevice);

  AttireLocalDataSource? localDataSource;
  if (config.useLocalDatabase) {
    localDataSource = AttireLocalDataSource();
    await localDataSource.initialize();
  } else {
    try {
      await AuthService.initialize(config.coreConfig);
    } catch (e) {
      debugPrint('[AttireMain] Supabase initialization warning: $e');
    }
  }

  runApp(AttireApp(config: config, localDataSource: localDataSource));
}
