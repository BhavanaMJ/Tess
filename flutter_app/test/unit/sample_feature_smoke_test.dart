import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/app/app.dart';
import '../database/sqflite_test_helper.dart';
import '../fixtures/test_fixtures.dart';
import '../helpers/pump_app.dart';

class _MockCallback extends Mock {
  void call();
}

void main() {
  group('Testing Infrastructure Smoke Verification', () {
    test('mocktail and fixtures work without codegen', () {
      final callback = _MockCallback();
      when(() => callback.call()).thenReturn(null);

      callback();

      verify(() => callback.call()).called(1);
      expect(TestFixtures.sampleEmail, contains('@'));
    });

    test('in-memory SQLite FFI database supports CRUD and constraints',
        () async {
      final db = await openInMemoryTestDatabase(
        onCreate: (db, version) async {
          await db.execute(
            'CREATE TABLE items (id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL)',
          );
        },
      );

      final insertedId = await db.insert('items', {'code': 'TESS-001'});
      expect(insertedId, 1);

      final rows = await db.query('items');
      expect(rows.length, 1);
      expect(rows.first['code'], 'TESS-001');

      // Duplicate unique constraint verification
      await expectLater(
        () => db.insert('items', {'code': 'TESS-001'}),
        throwsException,
      );

      await db.close();
    });

    testWidgets('TessApp renders LoginScreen when unauthenticated',
        (tester) async {
      final fakeAuth = FakeAuthService(initialAuthenticated: false);
      await pumpTestWidget(
        tester,
        TessApp(authService: fakeAuth),
      );
      await tester.pump();

      expect(find.text('Welcome to TESS'), findsOneWidget);
      expect(find.text('See Where Today Takes You.'), findsOneWidget);
      expect(find.byType(Scaffold), findsWidgets);
    });
  });
}
