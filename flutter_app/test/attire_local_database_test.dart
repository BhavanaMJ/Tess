import 'package:tess/features/wardrobe/data/local/attire_local_outfit_repository.dart';
import 'package:tess/features/wardrobe/data/local/attire_local_laundry_repository.dart';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/features/wardrobe/app/attire_app.dart';
import 'package:tess/features/wardrobe/data/local/attire_database.dart';
import 'package:tess/features/wardrobe/data/local/attire_image_storage.dart';
import 'package:tess/features/wardrobe/data/local/attire_local_data_source.dart';
import 'package:tess/features/wardrobe/data/repositories/wardrobe_repository_impl.dart';
import 'package:tess/features/wardrobe/domain/entities/category.dart';
import 'package:tess/features/wardrobe/domain/entities/garment.dart';
import 'package:tess/features/wardrobe/domain/entities/laundry_status.dart';
import 'package:tess/features/wardrobe/presentation/controllers/wardrobe_controller.dart';
import 'package:tess/features/wardrobe/presentation/screens/wardrobe_overview_screen.dart';
import 'package:tess/features/wardrobe/presentation/widgets/garment_image_placeholder.dart';

import 'test_helpers.dart';

void main() {
  sqfliteFfiInit();
  final ffiFactory = databaseFactoryFfi;

  late Directory tempDir;
  late String dbPath;

  setUp(() async {
    tempDir = await Directory.systemTemp.createTemp('attire_db_test_');
    dbPath = p.join(tempDir.path, 'attire_test.db');
  });

  tearDown(() async {
    if (await tempDir.exists()) {
      await tempDir.delete(recursive: true);
    }
  });

  Garment buildGarment({
    required String id,
    String userId = 'user-1',
    required String name,
    String category = 'Tops',
    String? subcategory = 'T-Shirts',
    String color = 'Navy Blue',
    LaundryStatus? laundryStatus = LaundryStatus.clean,
    bool isFavorite = false,
    String? brand,
    double? price,
    String? imageRef,
  }) {
    final now = DateTime.utc(2026, 12, 24, 1, 0, 0);
    return Garment(
      id: id,
      userId: userId,
      name: name,
      mainCategory: category,
      subcategory: subcategory,
      primaryColor: color,
      laundryStatus: laundryStatus,
      isFavorite: isFavorite,
      brand: brand,
      purchasePrice: price,
      originalImageRef: imageRef,
      processedImageRef: imageRef,
      thumbnailRef: imageRef,
      createdAt: now,
      updatedAt: now,
    );
  }

  test('styling includes dresses and ethnic separates but excludes dirty garments', () async {
    final db = AttireDatabase();
    await db.open(overridePath: dbPath, factory: ffiFactory);
    final ds = AttireLocalDataSource(database: db);
    await ds.upsertGarment(buildGarment(id:'kurta',name:'Kurta',category:'Ethnic wear',subcategory:'Kurtas',color:'Red'));
    await ds.upsertGarment(buildGarment(id:'pants',name:'Pants',category:'Bottoms',color:'White'));
    await ds.upsertGarment(buildGarment(id:'dress',name:'Dress',category:'Dresses',color:'Blue'));
    await ds.upsertGarment(buildGarment(id:'dirty',name:'Dirty',category:'Bottoms',laundryStatus:null));
    final repo = AttireLocalOutfitRepository(ds,'user-1');
    final recs = await repo.generateRecommendations();
    expect(recs.map((r)=>r.garmentIds.toSet()), containsAll([{'kurta','pants'},{'dress'}]));
    expect(recs.expand((r)=>r.garmentIds), isNot(contains('dirty')));
    expect((await repo.generateRecommendations(colorPalette:'Blue')).single.garmentIds, ['dress']);
    expect((await repo.generateGuidedStyling('kurta')).single.garmentIds, ['kurta','pants']);
    await db.close();
  });

  test('outfit calendar persists, confirms once, corrects and undoes atomically', () async {
    final db=AttireDatabase();
    await db.open(overridePath:dbPath,factory:ffiFactory,targetVersion:3);
    var ds=AttireLocalDataSource(database:db);
    await ds.upsertGarment(buildGarment(id:'outfit-top',name:'Top'));
    await ds.upsertGarment(buildGarment(id:'outfit-bottom',name:'Bottom',category:'Bottoms'));
    await db.close();
    final upgraded=AttireDatabase();
    await upgraded.open(overridePath:dbPath,factory:ffiFactory);
    ds=AttireLocalDataSource(database:upgraded);
    var repo=AttireLocalOutfitRepository(ds,'user-1');
    final date=DateTime.now().subtract(const Duration(days:1));
    final outfit=await repo.createOutfit(name:'Work look',occasion:'Work',garmentIds:['outfit-top','outfit-bottom']);
    expect(outfit.items.map((item)=>item.name),['Top','Bottom']);
    expect((await repo.generateGuidedStyling('outfit-top')).single.garmentIds,contains('outfit-bottom'));
    expect(await AttireLocalOutfitRepository(ds,'other').getOutfits(),isEmpty);
    final plan=await repo.createPlan(outfitId:outfit.id,plannedDate:date,occasion:'Work');
    expect((await ds.getGarmentById('outfit-top',userId:'user-1'))!.wearCount,0);
    final wear=await repo.recordActualWear(planId:plan.id,actualWornDate:date,idempotencyKey:'same');
    expect((await repo.recordActualWear(planId:plan.id,actualWornDate:date,idempotencyKey:'same')).id,wear.id);
    expect((await repo.getDayDetail(date)).plans.single.isWorn,isTrue);
    expect((await ds.getGarmentById('outfit-top',userId:'user-1'))!.wearCount,1);
    expect((await ds.getGarmentById('outfit-top',userId:'user-1'))!.laundryStatus,LaundryStatus.clean);
    await upgraded.close();
    final reopened=AttireDatabase();
    await reopened.open(overridePath:dbPath,factory:ffiFactory);
    ds=AttireLocalDataSource(database:reopened);
    repo=AttireLocalOutfitRepository(ds,'user-1');
    expect((await repo.getOutfit(outfit.id)).wearCount,1);
    expect((await repo.getOutfitHistory()).single.id,wear.id);
    final corrected=date.subtract(const Duration(days:2));
    await repo.updateActualWear(wearId:wear.id,actualWornDate:corrected);
    expect((await repo.getDayDetail(date)).actualWears,isEmpty);
    expect((await repo.getDayDetail(corrected)).actualWears.single.id,wear.id);
    expect((await ds.listConfirmedWears('outfit-top',userId:'user-1')).length,1);
    await repo.deleteActualWear(wear.id);
    expect((await repo.getOutfit(outfit.id)).wearCount,0);
    expect((await ds.getGarmentById('outfit-top',userId:'user-1'))!.wearCount,0);
    expect((await ds.getGarmentById('outfit-bottom',userId:'user-1'))!.lastWornDate,isNull);
    expect((await repo.getDayDetail(date)).plans.single.isWorn,isFalse);
    expect((await repo.getWeather(date)).isForecastAvailable,isFalse);
    await reopened.close();
  });

  test('custom categories are user scoped and cannot orphan garments', () async {
    final db=AttireDatabase();await db.open(overridePath:dbPath,factory:ffiFactory);
    final ds=AttireLocalDataSource(database:db);
    await ds.manageCustomCategory('user-1',name:'Formal');
    final cat=(await ds.getCategories(userId:'user-1')).firstWhere((c)=>c.name=='Formal');
    await ds.upsertGarment(buildGarment(id:'CAT-1',name:'Suit',category:'Formal'));
    await expectLater(ds.manageCustomCategory('other',id:cat.id,name:'Wrong'),throwsA(isA<AttireDatabaseException>()));
    await ds.manageCustomCategory('user-1',id:cat.id,name:'Office');
    expect((await ds.getGarmentById('CAT-1',userId:'user-1'))!.mainCategory,'Office');
    await expectLater(ds.manageCustomCategory('user-1',id:cat.id,remove:true),throwsA(isA<AttireDatabaseException>()));
    expect((await ds.getCategories(userId:'other')).where((c)=>c.name=='Office'),isEmpty);
    await db.close();
  });

  test('local laundry batch persists and completion increments wash count only once', () async {
    final db=AttireDatabase();
    await db.open(overridePath:dbPath,factory:ffiFactory);
    final ds=AttireLocalDataSource(database:db);
    await ds.upsertGarment(buildGarment(id:'LAUNDRY-1',name:'Top'));
    final repo=AttireLocalLaundryRepository(ds,'user-1');
    final batch=await repo.createBatch(['LAUNDRY-1']);
    expect((await repo.getLaundryStats()).washingCount,1);
    await repo.advanceBatchStatus(batch.id,'DRYING');
    await db.close();
    final reopened=AttireDatabase();
    await reopened.open(overridePath:dbPath,factory:ffiFactory);
    final persisted=AttireLocalLaundryRepository(AttireLocalDataSource(database:reopened),'user-1');
    expect((await persisted.getBatch(batch.id))!.status,'DRYING');
    await persisted.advanceBatchStatus(batch.id,'COMPLETED');
    await persisted.advanceBatchStatus(batch.id,'COMPLETED');
    final items=await persisted.getLaundryItems();
    expect(items.single.washCount,1);
    expect(items.single.laundryStatus,LaundryStatus.clean);
    expect(items.single.activeBatchId,isNull);
    expect(await persisted.getGarmentLaundryHistory('LAUNDRY-1'),hasLength(3));
    expect(await AttireLocalLaundryRepository(AttireLocalDataSource(database:reopened),'other').getBatches(),isEmpty);
    await reopened.close();
  });

  test('confirmed wears count separately, persist, preserve laundry and isolate users', () async {
    final db = AttireDatabase();
    await db.open(overridePath: dbPath, factory: ffiFactory);
    final ds = AttireLocalDataSource(database: db);
    await ds.upsertGarment(buildGarment(id: 'WEAR-1', name: 'Shirt', price: 300));
    final time = DateTime.now().toUtc().subtract(const Duration(days: 2));
    await ds.recordConfirmedWear('WEAR-1', userId: 'user-1', wornAt: time);
    final updated = await ds.recordConfirmedWear('WEAR-1', userId: 'user-1',
        wornAt: time.add(const Duration(hours: 1)));
    expect(updated.wearCount, 2);
    expect(updated.laundryStatus, LaundryStatus.clean);
    expect(updated.washCount, 0);
    expect(await ds.listConfirmedWears('WEAR-1', userId: 'other'), isEmpty);
    await expectLater(() => ds.recordConfirmedWear('WEAR-1', userId: 'other'),
        throwsA(isA<AttireDatabaseException>()));
    await db.close();
    final reopened = AttireDatabase();
    await reopened.open(overridePath: dbPath, factory: ffiFactory);
    final persisted = AttireLocalDataSource(database: reopened);
    expect((await persisted.getGarmentById('WEAR-1', userId: 'user-1'))!.wearCount, 2);
    expect(await persisted.listConfirmedWears('WEAR-1', userId: 'user-1'), hasLength(2));
    await persisted.deleteGarment('WEAR-1', userId: 'user-1');
    expect(await persisted.listConfirmedWears('WEAR-1', userId: 'user-1'), hasLength(2));
    await reopened.close();
  });

  group('Attire Local SQLite & Night 1 WRD-01..WRD-09', () {
    test(
        'creates database, seeds 10 default categories idempotently, and reopens cleanly',
        () async {
      final db1 = AttireDatabase();
      await db1.open(overridePath: dbPath, factory: ffiFactory);
      final ds1 = AttireLocalDataSource(database: db1);
      await ds1.initialize(overridePath: dbPath, factory: ffiFactory);

      final cats1 = await ds1.getCategories();
      expect(cats1.length, WardrobeCategory.defaultCategories.length);
      expect(cats1.map((c) => c.name),
          containsAll(['Tops', 'Bottoms', 'Ethnic wear', 'Accessories']));
      await db1.close();

      // Reopen and ensure no duplicate categories are created
      final db2 = AttireDatabase();
      await db2.open(overridePath: dbPath, factory: ffiFactory);
      final ds2 = AttireLocalDataSource(database: db2);
      final cats2 = await ds2.getCategories();
      expect(cats2.length, WardrobeCategory.defaultCategories.length);
      await db2.close();
    });

    test(
        'WRD-07: saves custom category and prevents case-insensitive duplicates',
        () async {
      final db = AttireDatabase();
      await db.open(overridePath: dbPath, factory: ffiFactory);
      final ds = AttireLocalDataSource(database: db);

      final saved = await ds.saveCategory(
        const WardrobeCategory(
          id: 'cat_custom_1',
          name: 'Workwear',
          subcategories: ['Blazers', 'Slacks'],
          orderIndex: 11,
        ),
        userId: 'user-1',
      );
      expect(saved.name, 'Workwear');

      await expectLater(
        () => ds.saveCategory(
          const WardrobeCategory(id: 'cat_custom_2', name: 'workwear'),
          userId: 'user-1',
        ),
        throwsA(isA<AttireDatabaseException>()),
      );
      await db.close();
    });

    test(
        'WRD-01, WRD-03, WRD-04, WRD-05, WRD-06, WRD-09: full CRUD & dashboard persist across restart',
        () async {
      final auth = FakeAuthService(initialAuthenticated: true);
      final db1 = AttireDatabase();
      await db1.open(overridePath: dbPath, factory: ffiFactory);
      final ds1 = AttireLocalDataSource(database: db1);
      final imageStorage =
          AttireImageStorage(baseDirProvider: () async => tempDir);

      final repo1 = WardrobeRepositoryImpl(
        authService: auth,
        localDataSource: ds1,
        imageStorage: imageStorage,
        useLocalOnly: true,
      );

      // WRD-01: Add garments (with and without image)
      const uid = 'tess_default_user';
      await repo1.saveGarment(buildGarment(
        id: 'CLO-101',
        userId: uid,
        name: 'Indigo Linen Shirt',
        category: 'Tops',
        color: 'Navy Blue',
        brand: 'FabIndia',
        price: 1899.0,
        laundryStatus: LaundryStatus.clean,
        isFavorite: true,
      ));
      await repo1.saveGarment(buildGarment(
        id: 'CLO-102',
        userId: uid,
        name: 'Charcoal Chinos',
        category: 'Bottoms',
        subcategory: 'Trousers',
        color: 'Charcoal',
        laundryStatus: LaundryStatus.washing,
      ));

      // WRD-09: Dashboard stats before restart
      final stats1 = await repo1.getStats();
      expect(stats1.totalGarments, 2);
      expect(stats1.cleanCount, 1);
      expect(stats1.inLaundryCount, 1);

      // Simulate app restart: close DB, create new DB + Repository instances
      await db1.close();

      final db2 = AttireDatabase();
      await db2.open(overridePath: dbPath, factory: ffiFactory);
      final ds2 = AttireLocalDataSource(database: db2);
      final repo2 = WardrobeRepositoryImpl(
        authService: auth,
        localDataSource: ds2,
        imageStorage: imageStorage,
        useLocalOnly: true,
      );

      // WRD-05: Catalogue survives restart
      final catalogue = await repo2.getGarments();
      expect(catalogue.length, 2);

      // WRD-06: Detail retrieval survives restart
      final detail = await repo2.getGarmentById('CLO-101');
      expect(detail, isNotNull);
      expect(detail!.name, 'Indigo Linen Shirt');
      expect(detail.brand, 'FabIndia');
      expect(detail.purchasePrice, 1899.0);
      expect(detail.isFavorite, isTrue);

      // WRD-03: Edit garment survives restart
      await repo2.updateGarment(
          detail.copyWith(name: 'Indigo Linen Kurta Shirt', size: 'L'));
      final edited = await repo2.getGarmentById('CLO-101');
      expect(edited!.name, 'Indigo Linen Kurta Shirt');
      expect(edited.size, 'L');
      expect(edited.brand, 'FabIndia'); // Unchanged field preserved

      // WRD-04: Delete garment & verify stats update and persistence across restart
      final deleted = await repo2.deleteGarment('CLO-102');
      expect(deleted, isTrue);
      final afterDelete = await repo2.getGarments();
      expect(afterDelete.map((g) => g.id), ['CLO-101']);

      final stats2 = await repo2.getStats();
      expect(stats2.totalGarments, 1);
      expect(stats2.inLaundryCount, 0);

      await db2.close();
    });

    test(
        'WRD-08: case-insensitive search, multi-filter combinations, and sorting on SQLite',
        () async {
      final auth = FakeAuthService(initialAuthenticated: true);
      final db = AttireDatabase();
      await db.open(overridePath: dbPath, factory: ffiFactory);
      final ds = AttireLocalDataSource(database: db);
      final repo = WardrobeRepositoryImpl(
        authService: auth,
        localDataSource: ds,
        useLocalOnly: true,
      );

      const uid = 'tess_default_user';
      await repo.saveGarment(buildGarment(
        id: 'CLO-201',
        userId: uid,
        name: 'White Oxford Shirt',
        category: 'Tops',
        color: 'White',
        brand: 'Uniqlo',
        isFavorite: true,
        laundryStatus: LaundryStatus.clean,
      ));
      await repo.saveGarment(buildGarment(
        id: 'CLO-202',
        userId: uid,
        name: 'Black Denim Jacket',
        category: 'Outerwear',
        color: 'Black',
        brand: 'Levis',
        isFavorite: false,
        laundryStatus: LaundryStatus.worn,
      ));
      await repo.saveGarment(buildGarment(
        id: 'CLO-203',
        userId: uid,
        name: 'Blue Polo Tee',
        category: 'Tops',
        color: 'Blue',
        brand: 'Uniqlo',
        isFavorite: false,
        laundryStatus: LaundryStatus.clean,
      ));

      final searchUniqlo = await repo.getGarments(search: 'uniqlo');
      expect(searchUniqlo.length, 2);

      final favTops = await repo.getGarments(
        category: 'tops',
        favoritesOnly: true,
        laundryStatus: LaundryStatus.clean,
      );
      expect(favTops.map((g) => g.id), ['CLO-201']);

      final sortedByNameAsc =
          await repo.getGarments(sortBy: 'name', sortOrder: 'asc');
      expect(
        sortedByNameAsc.map((g) => g.name).toList(),
        ['Black Denim Jacket', 'Blue Polo Tee', 'White Oxford Shirt'],
      );

      final controller = WardrobeController(repository: repo);
      await controller.loadInitialData();
      controller.setCategoryFilter('Tops');
      expect(controller.filteredGarments.length, 2);
      controller.clearAllFilters();
      expect(controller.filteredGarments.length, 3);

      await db.close();
    });

    test(
        'WRD-02: persists local image files and protects shared image references on delete',
        () async {
      final auth = FakeAuthService(initialAuthenticated: true);
      final db = AttireDatabase();
      await db.open(overridePath: dbPath, factory: ffiFactory);
      final ds = AttireLocalDataSource(database: db);
      final imageStorage =
          AttireImageStorage(baseDirProvider: () async => tempDir);
      final repo = WardrobeRepositoryImpl(
        authService: auth,
        localDataSource: ds,
        imageStorage: imageStorage,
        useLocalOnly: true,
      );

      // Create a temporary picked image file
      final sourceImage = File(p.join(tempDir.path, 'picked_photo.jpg'));
      await sourceImage.writeAsBytes([0xFF, 0xD8, 0xFF, 0xE0]);

      final persistedPath = await imageStorage.persistPickedImage(
        sourceImage.path,
        garmentId: 'CLO-301',
      );
      expect(await File(persistedPath).exists(), isTrue);
      expect(AttireImageStorage.isLocalFileRef(persistedPath), isTrue);

      const uid = 'tess_default_user';
      await repo.saveGarment(buildGarment(
        id: 'CLO-301',
        userId: uid,
        name: 'Photo Shirt 1',
        imageRef: persistedPath,
      ));
      await repo.saveGarment(buildGarment(
        id: 'CLO-302',
        userId: uid,
        name: 'Photo Shirt 2',
        imageRef: persistedPath,
      ));

      // Deleting CLO-301 must NOT delete the file because CLO-302 still references it
      await repo.deleteGarment('CLO-301');
      expect(await File(persistedPath).exists(), isTrue);

      // Deleting CLO-302 (no remaining references) safely cleans up the managed file
      await repo.deleteGarment('CLO-302');
      expect(await File(persistedPath).exists(), isFalse);

      await db.close();
    });

    testWidgets(
        'WRD-02 & WRD-09: GarmentImagePlaceholder handles missing local file gracefully and AttireApp launches',
        (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: GarmentImagePlaceholder(
              imageUrl: p.join(tempDir.path, 'nonexistent.jpg'),
              category: 'Tops',
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byIcon(Icons.checkroom_rounded), findsOneWidget);

      final auth = FakeAuthService(initialAuthenticated: true);
      final db = AttireDatabase();
      await tester.runAsync(() async {
        await db.open(overridePath: dbPath, factory: ffiFactory);
      });
      final ds = AttireLocalDataSource(database: db);
      final repo = WardrobeRepositoryImpl(
        authService: auth,
        localDataSource: ds,
        useLocalOnly: true,
      );

      await tester.pumpWidget(
        AttireApp(
          config: AttireConfig.development(useLocalDatabase: true),
          authService: auth,
          localDataSource: ds,
          repository: repo,
        ),
      );
      // The real SQLite queries run on FFI isolates. Wait for the
      // loaded dashboard, not just for the first widget frame.
      for (var i = 0; i < 100; i++) {
        await tester.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 50)));
        await tester.pump(const Duration(milliseconds: 50));
        if (find.byType(RefreshIndicator).evaluate().isNotEmpty &&
            find.byType(CircularProgressIndicator).evaluate().isEmpty) {
          break;
        }
      }
      expect(find.byType(WardrobeOverviewScreen), findsOneWidget);
      expect(find.byType(RefreshIndicator), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsNothing);
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.runAsync(() => db.close());
    });
  });
}