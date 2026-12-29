import 'package:flutter/material.dart';

import '../config/orna_config.dart';
import '../data/local/orna_local_repository.dart';
import '../theme/orna_theme.dart';
import 'orna_shell_screen.dart';

/// Independent Root Widget for the Orna Flutter Application.
class OrnaApp extends StatelessWidget {
  final OrnaConfig? config;
  final OrnaLocalRepository localRepository;
  final Widget? home;

  const OrnaApp({
    super.key,
    this.config,
    required this.localRepository,
    this.home,
  });

  @override
  Widget build(BuildContext context) {
    final cfg = config ?? OrnaConfig.development();
    return MaterialApp(
      title: cfg.appName,
      debugShowCheckedModeBanner: false,
      theme: OrnaTheme.lightTheme,
      darkTheme: OrnaTheme.darkTheme,
      home: home ?? OrnaShellScreen(localRepository: localRepository),
    );
  }
}

