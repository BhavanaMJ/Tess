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
  final config = PiggyConfig.development(useLocalDatabase: isAndroidLocal);

  PiggyLocalLedgerRepository? localRepository;
  if (config.useLocalDatabase) {
    final localDataSource = LocalPiggyDataSource();
    await localDataSource.initialize();
    localRepository = PiggyLocalLedgerRepository(localDataSource);
  } else {
    try {
      await AuthService.initialize(config.coreConfig);
    } catch (e) {
      debugPrint('[PiggyMain] Supabase initialization warning: $e');
    }
  }

  runApp(PiggyApp(config: config, localRepository: localRepository));
}

