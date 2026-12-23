/// Abstract data-source boundary for Piggy persistence.
///
/// Allows Piggy to support both the existing remote [PiggyApiService]
/// (used on Web / server-backed mode) and [LocalPiggyDataSource]
/// (used for Android-first, offline SQLite persistence).
abstract class PiggyDataSource {
  /// Human-readable identifier for this data source (e.g. 'local_sqlite', 'remote_api').
  String get sourceName;

  /// Whether the underlying persistence layer is initialized and ready.
  bool get isReady;

  /// Initializes the data source.
  Future<void> initialize();

  /// Releases any open resources held by the data source.
  Future<void> close();
}

