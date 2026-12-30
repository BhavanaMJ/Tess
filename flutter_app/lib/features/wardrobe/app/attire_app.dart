import 'package:flutter/material.dart';
import '../../auth/screens/login_screen.dart';
import '../../../core/auth/auth_service.dart';
import '../../../core/auth/auth_state.dart';
import '../../../core/config/app_config.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/theme/theme_controller.dart';
import '../data/local/attire_local_data_source.dart';
import '../data/repositories/wardrobe_repository_impl.dart';
import '../domain/repositories/wardrobe_repository.dart';
import '../presentation/screens/wardrobe_overview_screen.dart';

/// Attire-specific application configuration.
/// Reuses TESS network/auth AppConfig without modifying shared TESS routing.
class AttireConfig {
  final String appName;
  final bool useLocalDatabase;
  final AppConfig coreConfig;

  const AttireConfig({
    this.appName = 'Attire',
    this.useLocalDatabase = false,
    required this.coreConfig,
  });

  factory AttireConfig.development({bool useLocalDatabase = false}) {
    return AttireConfig(
      useLocalDatabase: useLocalDatabase,
      coreConfig: AppConfig.development(),
    );
  }

  factory AttireConfig.production({bool useLocalDatabase = false}) {
    return AttireConfig(
      useLocalDatabase: useLocalDatabase,
      coreConfig: AppConfig.production(),
    );
  }
}

/// Independent Root Widget for the Attire Flutter Application.
/// Launches directly into the existing Wardrobe experience with local SQLite persistence.
class AttireApp extends StatelessWidget {
  final AttireConfig? config;
  final AuthService? authService;
  final AttireLocalDataSource? localDataSource;
  final WardrobeRepository? repository;
  final Widget? authenticatedHome;

  const AttireApp({
    super.key,
    this.config,
    this.authService,
    this.localDataSource,
    this.repository,
    this.authenticatedHome,
  });

  Widget _buildHome(AttireConfig cfg) {
    if (authenticatedHome != null) return authenticatedHome!;
    final repo = repository ??
        WardrobeRepositoryImpl(
          authService: authService,
          localDataSource: localDataSource,
          useLocalOnly: cfg.useLocalDatabase,
        );
    return WardrobeOverviewScreen(
      repository: repo,
      authService: authService,
    );
  }

  @override
  Widget build(BuildContext context) {
    final cfg = config ?? AttireConfig.development();
    return AnimatedBuilder(
      animation: ThemeController.instance,
      builder: (context, _) {
        return MaterialApp(
          title: cfg.appName,
          debugShowCheckedModeBanner: false,
          theme: AppTheme.lightTheme,
          darkTheme: AppTheme.darkTheme,
          themeMode: ThemeController.instance.themeMode,
          home: cfg.useLocalDatabase
              ? _buildHome(cfg)
              : AttireAuthGate(
                  authService: authService,
                  authenticatedHome: _buildHome(cfg),
                ),
        );
      },
    );
  }
}

class AttireAuthGate extends StatelessWidget {
  final AuthService? authService;
  final Widget authenticatedHome;

  const AttireAuthGate({
    super.key,
    this.authService,
    required this.authenticatedHome,
  });

  @override
  Widget build(BuildContext context) {
    final service = authService ?? AuthService();
    return StreamBuilder<TessAuthState>(
      stream: service.authStateChanges,
      builder: (context, snapshot) {
        final isAuthed = (snapshot.hasData && snapshot.data!.isAuthenticated) ||
            service.isAuthenticated;
        if (isAuthed) {
          return authenticatedHome;
        }
        if (const bool.fromEnvironment('TESS_HOSTED_ATTIRE')) return LoginScreen(authService:service);
        return authenticatedHome;
      },
    );
  }
}

