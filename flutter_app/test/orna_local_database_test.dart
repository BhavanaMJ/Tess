import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/orna/data/local/orna_database.dart';
import 'package:tess/orna/data/local/orna_local_repository.dart';
import 'package:tess/orna/features/controller/orna_controller.dart';
import 'package:tess/orna/data/local/orna_photo_storage.dart';

import 'database/sqflite_test_helper.dart';

void main() {
  late Directory tempDir;
  late OrnaDatabase db;
  late OrnaPhotoStorage photoStorage;
  late OrnaLocalRepository repo;

  setUp(() async {
    initSqfliteFfiForTests();
    tempDir = await Directory.systemTemp.createTemp('orna_db_test_');
    db = OrnaDatabase();
    await db.open(
      overridePath: p.join(tempDir.path, 'orna_test.db'),
      factory: databaseFactoryFfi,
    );
    photoStorage = OrnaPhotoStorage(baseDirProvider: () async => tempDir);
    repo = OrnaLocalRepository(database: db, photoStorage: photoStorage);
  });

  tearDown(() async {
    await db.close();
    if (await tempDir.exists()) {
      await tempDir.delete(recursive: true);
    }
  });

  test('wear history is atomic, supports multi-item and same-day wear, isolates users and survives deletion', () async {
    final ring = await repo.createItem(name: 'Silver Ring');
    final pendant = await repo.createItem(name: 'Emerald Pendant',
      metalDetails: const OrnaMetalInput(metalType: 'Gold'));
    expect(pendant.matchesSearch('emerald gold'), isTrue);
    expect(pendant.matchesSearch('silver'), isFalse);
    final date = DateTime.now().toUtc().subtract(const Duration(days: 2));
    await repo.recordWear([ring.id, pendant.id, ring.id], wornAt: date);
    await repo.recordWear([ring.id], wornAt: date.add(const Duration(hours: 1)));
    expect(await repo.listWearHistory(itemId: ring.id), hasLength(2));
    expect(await repo.listWearHistory(), hasLength(3));
    await expectLater(() => repo.recordWear([ring.id, 'missing']), throwsA(isA<OrnaValidationException>()));
    expect(await repo.listWearHistory(), hasLength(3));
    final other = OrnaLocalRepository(database: db, userId: 'other');
    expect(await other.listWearHistory(), isEmpty);
    await repo.deleteItem(ring.id);
    await db.close();
    final reopened = OrnaDatabase();
    await reopened.open(overridePath: p.join(tempDir.path, 'orna_test.db'), factory: databaseFactoryFfi);
    final persisted = OrnaLocalRepository(database: reopened);
    expect(await persisted.listWearHistory(itemId: ring.id), hasLength(2));
    await reopened.close();
  });

  test('structured catalogue filters combine with text search', () async {
    await repo.createItem(name:'Gold Emerald Ring',metalDetails:const OrnaMetalInput(metalType:'Gold'),
      gemstoneDetails:[const OrnaGemstoneInput(stoneType:'Emerald')]);
    await repo.createItem(name:'Silver Ring',metalDetails:const OrnaMetalInput(metalType:'Silver'));
    final controller=OrnaController(repository:repo);
    await controller.loadAll();
    controller.setSearchQuery('ring');
    controller.setStructuredFilters(metal:'Gold',gemstone:'Emerald');
    expect(controller.items.single.name,'Gold Emerald Ring');
    controller.setStructuredFilters(withPhotos:true);
    expect(controller.items,isEmpty);
    controller.setStructuredFilters();
    expect(controller.items,hasLength(2));
    controller.dispose();
  });

  test('correct and undo multi-piece wear without changing the jewellery', () async {
    final ring = await repo.createItem(name:'Ring');
    final chain = await repo.createItem(name:'Chain');
    await repo.recordWear([ring.id,chain.id]);
    final event = (await repo.listWearHistory()).first['event_id'] as String;
    final other = OrnaLocalRepository(database:db,userId:'other');
    await expectLater(other.undoWear(event),throwsA(isA<OrnaValidationException>()));
    final day = DateTime.now().subtract(const Duration(days:3));
    await repo.updateWearDate(event,day);
    expect((await repo.listWearHistory()).every((r)=>r['worn_at']==day.toUtc().toIso8601String()),isTrue);
    await repo.undoWear(event);
    expect(await repo.listWearHistory(),isEmpty);
    expect(await repo.listItems(),hasLength(2));
  });

  test('seeds default categories idempotently without duplicates', () async {
    await repo.seedDefaultCategories();
    await repo.seedDefaultCategories();

    final categories = await repo.listCategories();
    expect(categories.length, 10);
    expect(categories.map((c) => c.name),
        containsAll(['Rings', 'Necklaces', 'Earrings', 'Other']));
  });

  test('persists data across database close and reopen', () async {
    await repo.seedDefaultCategories();
    final cats = await repo.listCategories();
    final created = await repo.createItem(
      name: 'Heirloom Gold Bangle',
      categoryId: cats.first.id,
      notes: 'Family piece',
      purchasePrice: '45000',
    );
    await db.close();

    final reopenedDb = OrnaDatabase();
    await reopenedDb.open(
      overridePath: p.join(tempDir.path, 'orna_test.db'),
      factory: databaseFactoryFfi,
    );
    final reopenedRepo =
        OrnaLocalRepository(database: reopenedDb, photoStorage: photoStorage);
    final loaded = await reopenedRepo.getItemById(created.id);

    expect(loaded, isNotNull);
    expect(loaded!.name, 'Heirloom Gold Bangle');
    expect(loaded.purchasePrice, '45000.00');
    expect(loaded.notes, 'Family piece');
    await reopenedDb.close();
  });

  test('allows saving minimal item without photo, metal, or gemstone',
      () async {
    final item = await repo.createItem(name: 'Simple Silver Band');

    expect(item.name, 'Simple Silver Band');
    expect(item.photos, isEmpty);
    expect(item.metalDetails, isNull);
    expect(item.gemstoneDetails, isEmpty);
    expect(item.purchasePrice, isNull);
    expect(item.estimatedValue, isNull);
  });

  test(
      'saves and updates optional metal and gemstone details and allows clearing',
      () async {
    final item = await repo.createItem(
      name: 'Emerald Pendant',
      metalDetails: const OrnaMetalInput(
        metalType: 'Gold',
        purity: '22K',
        weightGrams: 12.5,
        hallmark: 'BIS 916',
        finish: 'Antique',
      ),
      gemstoneDetails: const [
        OrnaGemstoneInput(
          stoneType: 'Emerald',
          cut: 'Oval',
          caratWeight: 1.8,
          color: 'Deep Green',
          clarity: 'VS',
          stoneCount: 1,
          setting: 'Bezel',
        ),
      ],
    );

    expect(item.metalDetails?.metalType, 'Gold');
    expect(item.metalDetails?.weightGrams, 12.5);
    expect(item.gemstoneDetails.length, 1);
    expect(item.gemstoneDetails.first.stoneType, 'Emerald');

    // Edit: preserve ID, clear metal, replace gemstone
    final updated = await repo.updateItem(
      itemId: item.id,
      name: 'Emerald Pendant Updated',
      clearMetalDetails: true,
      replaceGemstones: true,
      gemstoneDetails: const [
        OrnaGemstoneInput(stoneType: 'Ruby', stoneCount: 2),
      ],
    );

    expect(updated.id, item.id);
    expect(updated.name, 'Emerald Pendant Updated');
    expect(updated.metalDetails, isNull);
    expect(updated.gemstoneDetails.length, 1);
    expect(updated.gemstoneDetails.first.stoneType, 'Ruby');
    expect(updated.gemstoneDetails.first.stoneCount, 2);
  });

  test(
      'stores multiple photos in orna namespace and cleans up orphaned files on delete',
      () async {
    final src1 = File(p.join(tempDir.path, 'pic1.jpg'))
      ..writeAsBytesSync([1, 2, 3]);
    final src2 = File(p.join(tempDir.path, 'pic2.png'))
      ..writeAsBytesSync([4, 5, 6]);

    final item = await repo.createItem(
      name: 'Diamond Studs',
      photoSourcePaths: [src1.path, src2.path],
    );

    expect(item.photos.length, 2);
    for (final photo in item.photos) {
      expect(photo.localPath, contains(p.join('orna', 'photos')));
      expect(File(photo.localPath).existsSync(), isTrue);
    }

    // Remove first photo during edit; second must stay untouched
    final removedId = item.photos.first.id;
    final removedPath = item.photos.first.localPath;
    final keptPath = item.photos.last.localPath;

    final updated = await repo.updateItem(
      itemId: item.id,
      name: item.name,
      removePhotoIds: [removedId],
    );

    expect(updated.photos.length, 1);
    expect(File(removedPath).existsSync(), isFalse);
    expect(File(keptPath).existsSync(), isTrue);

    // Delete item -> remaining photo deleted too
    await repo.deleteItem(item.id);
    expect(File(keptPath).existsSync(), isFalse);
    expect(await repo.getItemById(item.id), isNull);
  });

  test('category CRUD prevents duplicates and preserves items when deleted',
      () async {
    final custom = await repo.createCategory('Nose Pins');
    expect(
      () => repo.createCategory('nose pins'),
      throwsA(isA<OrnaValidationException>()),
    );

    final item =
        await repo.createItem(name: 'Gold Nath', categoryId: custom.id);
    expect(item.categoryName, 'Nose Pins');

    final renamed = await repo.updateCategory(custom.id, 'Bridal Nose Pins');
    expect(renamed.name, 'Bridal Nose Pins');

    await repo.deleteCategory(custom.id);
    final afterDelete = await repo.getItemById(item.id);
    expect(afterDelete, isNotNull);
    expect(afterDelete!.categoryId, isNull);
    expect(afterDelete.categoryName, isNull);
  });

  test('validates invalid inputs and computes accurate dashboard summaries',
      () async {
    expect(
      () => repo.createItem(name: '   '),
      throwsA(isA<OrnaValidationException>()),
    );
    expect(
      () => repo.createItem(name: 'Ring', purchasePrice: '-100'),
      throwsA(isA<OrnaValidationException>()),
    );
    expect(
      () => repo.createItem(
        name: 'Ring',
        metalDetails: const OrnaMetalInput(metalType: 'Gold', weightGrams: -2),
      ),
      throwsA(isA<OrnaValidationException>()),
    );

    await repo.seedDefaultCategories();
    final cats = await repo.listCategories();

    await repo.createItem(
      name: 'Item 1',
      categoryId: cats.first.id,
      purchasePrice: '10000',
      metalDetails: const OrnaMetalInput(metalType: 'Gold', weightGrams: 5.0),
    );
    await repo.createItem(
      name: 'Item 2',
      categoryId: cats.first.id,
      estimatedValue: '25000',
      metalDetails: const OrnaMetalInput(metalType: 'Gold', weightGrams: 7.5),
    );

    final summary = await repo.getDashboardSummary();
    expect(summary.totalItems, 2);
    expect(summary.itemsWithPurchasePriceCount, 1);
    expect(summary.totalPurchaseValue, '10000.00');
    expect(summary.itemsWithEstimatedValueCount, 1);
    expect(summary.totalEstimatedValue, '25000.00');
    expect(summary.metalSummaries.single.metalType, 'Gold');
    expect(summary.metalSummaries.single.itemCount, 2);
    expect(summary.metalSummaries.single.totalWeightGrams, 12.5);
  });
}