/// Shared deterministic fixtures for TESS unit, widget, and database tests.
class TestFixtures {
  TestFixtures._();

  static final DateTime fixedNow = DateTime.utc(2026, 12, 16, 12, 0, 0);
  static const String sampleUserId = 'test-user-001';
  static const String sampleEmail = 'test@tess.local';
  static const String samplePassword = 'TestPassword123!';
}

