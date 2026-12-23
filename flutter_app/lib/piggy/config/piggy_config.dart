import '../../core/config/app_config.dart';

/// Piggy-specific application identity and configuration.
/// Reuses TESS network/auth AppConfig without depending on TESS UI or navigation.
class PiggyConfig {
  final String appName;
  final String brandName;
  final String tagline;
  final String currencyCode;
  final String currencySymbol;
  final String locale;
  final String apiPrefix;
  final bool useLocalDatabase;
  final AppConfig coreConfig;

  const PiggyConfig({
    this.appName = 'Piggy',
    this.brandName = 'Piggy Pastel',
    this.tagline = 'Small steps. Bigger goals.',
    this.currencyCode = 'INR',
    this.currencySymbol = '₹',
    this.locale = 'en-IN',
    this.apiPrefix = '/api/v1/piggy',
    this.useLocalDatabase = false,
    required this.coreConfig,
  });

  factory PiggyConfig.development({bool useLocalDatabase = false}) {
    return PiggyConfig(
      useLocalDatabase: useLocalDatabase,
      coreConfig: AppConfig.development(),
    );
  }

  factory PiggyConfig.production({bool useLocalDatabase = false}) {
    return PiggyConfig(
      useLocalDatabase: useLocalDatabase,
      coreConfig: AppConfig.production(),
    );
  }
}

