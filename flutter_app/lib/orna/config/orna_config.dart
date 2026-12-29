import '../../core/config/app_config.dart';

/// Orna-specific application identity and configuration.
/// Reuses TESS core AppConfig without depending on TESS shell UI.
class OrnaConfig {
  final String appName;
  final String tagline;
  final String currencyCode;
  final String currencySymbol;
  final String apiPrefix;
  final bool useLocalDatabase;
  final AppConfig coreConfig;

  const OrnaConfig({
    this.appName = 'Orna',
    this.tagline = 'Your personal jewellery vault.',
    this.currencyCode = 'INR',
    this.currencySymbol = '₹',
    this.apiPrefix = '/api/v1/orna',
    this.useLocalDatabase = true,
    required this.coreConfig,
  });

  factory OrnaConfig.development({bool useLocalDatabase = true}) {
    return OrnaConfig(
      useLocalDatabase: useLocalDatabase,
      coreConfig: AppConfig.development(),
    );
  }

  factory OrnaConfig.production({bool useLocalDatabase = true}) {
    return OrnaConfig(
      useLocalDatabase: useLocalDatabase,
      coreConfig: AppConfig.production(),
    );
  }
}

