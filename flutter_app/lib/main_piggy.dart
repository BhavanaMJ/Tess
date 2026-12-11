import 'package:flutter/material.dart';
import 'core/auth/auth_service.dart';
import 'piggy/app/piggy_app.dart';
import 'piggy/config/piggy_config.dart';
import 'piggy/theme/piggy_theme_controller.dart';

/// Independent Flutter entry point for Piggy.
/// Launch with: `flutter run -t lib/main_piggy.dart`
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await PiggyThemeController.instance.init();

  final config = PiggyConfig.development();
  try {
    await AuthService.initialize(config.coreConfig);
  } catch (e) {
    debugPrint('[PiggyMain] Supabase initialization warning: $e');
  }

  runApp(PiggyApp(config: config));
}

