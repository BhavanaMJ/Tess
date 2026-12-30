import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/orna/app/orna_app.dart';
import 'package:tess/orna/data/local/orna_database.dart';
import 'package:tess/orna/data/local/orna_local_repository.dart';
import 'package:tess/orna/data/local/orna_photo_storage.dart';

import 'database/sqflite_test_helper.dart';

void main() {
  late Directory tempDir;
  late OrnaDatabase db;
  late OrnaLocalRepository repo;

  setUp(() async {
    initSqfliteFfiForTests();
    tempDir = await Directory.systemTemp.createTemp('orna_widget_test_');
    db = OrnaDatabase();
    await db.open(
      overridePath: p.join(tempDir.path, 'orna_widget.db'),
      factory: databaseFactoryFfi,
    );
    repo = OrnaLocalRepository(
      database: db,
      photoStorage: OrnaPhotoStorage(baseDirProvider: () async => tempDir),
    );
  });

  tearDown(() async {
    await db.close();
    if (await tempDir.exists()) {
      await tempDir.delete(recursive: true);
    }
  });

  Future<void> settleDb(WidgetTester tester) async {
    // SQLite FFI completes on real asynchronous isolates. Keep pumping real
    // time while route transitions and DB-backed loading indicators settle.
    // A genuine stuck UI still fails with a bounded timeout.
    var idleFrames = 0;
    for (var i = 0; i < 100; i++) {
      await tester.runAsync(() => Future<void>.delayed(
          const Duration(milliseconds: 50)));
      await tester.pump(const Duration(milliseconds: 50));
      if (!tester.binding.hasScheduledFrame &&
          find.byType(CircularProgressIndicator).evaluate().isEmpty) {
        if (++idleFrames >= 5) return;
      } else {
        idleFrames = 0;
      }
    }
    fail('Orna database-backed UI did not settle within five seconds');
  }

  testWidgets(
      'Orna standalone end-to-end flow: empty -> add -> detail -> edit -> delete',
      (tester) async {
    await tester.pumpWidget(OrnaApp(localRepository: repo));
    await settleDb(tester);

    // Empty dashboard state
    expect(find.text('Your Jewellery Vault is Empty'), findsOneWidget);
    expect(find.text('Add First Jewellery'), findsOneWidget);

    // Open Add Jewellery form
    await tester.tap(find.text('Add First Jewellery'));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Jewellery Name *'),
      'Kundan Choker',
    );
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Purchase Price (₹)'),
      '75000',
    );

    // Scroll to Save button and tap
    await tester.scrollUntilVisible(
      find.text('Save Jewellery'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Save Jewellery'));
    await settleDb(tester);

    // Dashboard should now show 1 item and recorded purchase total
    expect(find.text('1'), findsWidgets);
    expect(find.text('Kundan Choker'), findsOneWidget);
    expect(find.text('₹75,000.00'), findsOneWidget);

    // Open Detail screen
    await tester.tap(find.text('Kundan Choker'));
    await settleDb(tester);
    expect(find.text('Jewellery Details'), findsOneWidget);

    // Edit item
    await tester.tap(find.byTooltip('Edit'));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Jewellery Name *'),
      'Royal Kundan Choker',
    );
    await tester.scrollUntilVisible(
      find.text('Save Changes'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Save Changes'));
    await settleDb(tester);

    expect(find.text('Royal Kundan Choker'), findsOneWidget);

    // Delete item with confirmation
    await tester.tap(find.byTooltip('Delete'));
    await tester.pumpAndSettle();
    expect(find.text('Delete Jewellery?'), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, 'Delete'));
    await settleDb(tester);

    // Back to empty dashboard
    expect(find.text('Your Jewellery Vault is Empty'), findsOneWidget);
  });
}