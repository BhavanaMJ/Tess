import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:tess/app/app.dart';
import '../test/test_helpers.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  group('TESS App Integration Smoke Test', () {
    testWidgets('launches TessApp and renders LoginScreen', (tester) async {
      SharedPreferences.setMockInitialValues({});
      final fakeAuth = FakeAuthService(initialAuthenticated: false);

      await tester.pumpWidget(TessApp(authService: fakeAuth));
      await tester.pumpAndSettle();

      expect(find.text('Welcome to TESS'), findsOneWidget);
      expect(find.text('See Where Today Takes You.'), findsOneWidget);
      expect(find.text('Sign In'), findsOneWidget);
    });
  });
}

