import 'package:flutter/material.dart';

import 'orna/app/orna_app.dart';
import 'orna/config/orna_config.dart';
import 'orna/data/local/orna_database.dart';
import 'orna/data/local/orna_local_repository.dart';

/// Independent Flutter entry point for Orna.
/// Launch with: `flutter run -t lib/main_orna.dart`
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  final config = OrnaConfig.development(useLocalDatabase: true);
  final database = OrnaDatabase();
  await database.open();

  final repository = OrnaLocalRepository(database: database);
  await repository.seedDefaultCategories();

  runApp(
    OrnaApp(
      config: config,
      localRepository: repository,
    ),
  );
}

