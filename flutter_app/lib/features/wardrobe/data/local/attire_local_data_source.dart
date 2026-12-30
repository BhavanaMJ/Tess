import 'dart:convert';
import 'dart:math';
import 'package:sqflite/sqflite.dart';

import '../../domain/entities/category.dart';
import '../../domain/entities/garment.dart';
import '../../domain/entities/laundry_status.dart';
import '../../domain/entities/wardrobe_stats.dart';
import 'attire_database.dart';

/// SQLite-backed local data source for Attire (`WRD-01` through `WRD-09`).
///
/// Ensures all garment, category, image-reference, search/filter, and dashboard
/// operations persist across restarts and work completely offline.
class AttireLocalDataSource {
  final AttireDatabase _database;
  bool _initialized = false;

  AttireLocalDataSource({AttireDatabase? database})
      : _database = database ?? AttireDatabase();

  AttireDatabase get database => _database;

  bool get isInitialized => _database.isOpen;

  Future<void> initialize({
    String? overridePath,
    DatabaseFactory? factory,
  }) async {
    if (_initialized && _database.isOpen) return;
    await _database.open(overridePath: overridePath, factory: factory);
    _initialized = true;
  }

  Future<Database> _ensureDb() async {
    if (!_database.isOpen) {
      await _database.open();
      _initialized = true;
    }
    return _database.database;
  }

  // ---------------------------------------------------------------------------
  // Categories (WRD-07)
  // ---------------------------------------------------------------------------

  Future<List<WardrobeCategory>> getCategories({String? userId}) async {
    final db = await _ensureDb();
    final where = userId != null ? 'user_id IS NULL OR user_id = ?' : null;
    final whereArgs = userId != null ? <Object?>[userId] : null;
    final rows = await db.query(
      'wardrobe_categories',
      where: where,
      whereArgs: whereArgs,
      orderBy: 'order_index ASC, name COLLATE NOCASE ASC',
    );
    return rows.map(_categoryFromRow).toList();
  }

  Future<void> upsertCategories(
    List<WardrobeCategory> categories, {
    String? userId,
  }) async {
    if (categories.isEmpty) return;
    final db = await _ensureDb();
    final now = DateTime.now().toUtc().toIso8601String();
    await db.transaction((txn) async {
      for (final cat in categories) {
        await txn.insert(
          'wardrobe_categories',
          {
            'id': cat.id,
            'user_id': userId,
            'name': cat.name,
            'icon_name': cat.iconName,
            'parent_category_id': cat.parentCategoryId,
            'subcategories_json': jsonEncode(cat.subcategories),
            'order_index': cat.orderIndex,
            'created_at': now,
          },
          conflictAlgorithm: ConflictAlgorithm.replace,
        );
      }
    });
  }

  Future<WardrobeCategory> saveCategory(
    WardrobeCategory category, {
    String? userId,
  }) async {
    final db = await _ensureDb();
    final trimmedName = category.name.trim();
    if (trimmedName.isEmpty) {
      throw const AttireDatabaseException('Category name cannot be empty.');
    }

    // Prevent accidental duplicate category names (case-insensitive)
    final existing = await db.query(
      'wardrobe_categories',
      where: 'LOWER(name) = LOWER(?) AND id != ?',
      whereArgs: [trimmedName, category.id],
      limit: 1,
    );
    if (existing.isNotEmpty) {
      throw AttireDatabaseException('Category "$trimmedName" already exists.');
    }

    final normalized = WardrobeCategory(
      id: category.id,
      name: trimmedName,
      iconName: category.iconName,
      parentCategoryId: category.parentCategoryId,
      subcategories: category.subcategories,
      orderIndex: category.orderIndex,
    );
    await upsertCategories([normalized], userId: userId);
    return normalized;
  }

  Future<bool> deleteCategory(String id) async {
    final db = await _ensureDb();
    final count = await db.delete(
      'wardrobe_categories',
      where: 'id = ?',
      whereArgs: [id],
    );
    return count > 0;
  }

  Future<void> manageCustomCategory(String userId, {String? id, String? name, bool remove = false}) async {
    final db = await _ensureDb();
    await db.transaction((txn) async {
      final existing = id == null ? <Map<String,Object?>>[] : await txn.query('wardrobe_categories',
        where:'id = ? AND user_id = ?',whereArgs:[id,userId]);
      if(id != null && existing.isEmpty) throw const AttireDatabaseException('Custom category not found');
      final old = existing.isEmpty ? null : existing.single['name'] as String;
      if(remove) {
        if(id==null) throw const AttireDatabaseException('Select a custom category');
        final usage = await txn.query('wardrobe_items',columns:['id'],
          where:'user_id = ? AND LOWER(main_category) = LOWER(?)',whereArgs:[userId,old],limit:1);
        if(usage.isNotEmpty) throw const AttireDatabaseException('Move garments to another category before deleting.');
        await txn.delete('wardrobe_categories',where:'id = ? AND user_id = ?',whereArgs:[id,userId]);
        return;
      }
      final trimmed = name?.trim() ?? '';
      if(trimmed.isEmpty) throw const AttireDatabaseException('Enter a category name');
      final duplicates=await txn.query('wardrobe_categories',where:'(user_id IS NULL OR user_id = ?) AND LOWER(name) = LOWER(?) AND id != ?',
        whereArgs:[userId,trimmed,id??''],limit:1);
      if(duplicates.isNotEmpty) throw const AttireDatabaseException('Category already exists');
      if(id==null) {
        await txn.insert('wardrobe_categories',{'id':'custom-${DateTime.now().microsecondsSinceEpoch}-${Random.secure().nextInt(1<<30)}',
          'user_id':userId,'name':trimmed,'order_index':100,'created_at':DateTime.now().toUtc().toIso8601String()});
      } else {
        await txn.update('wardrobe_categories',{'name':trimmed},where:'id = ? AND user_id = ?',whereArgs:[id,userId]);
        await txn.update('wardrobe_items',{'main_category':trimmed,'updated_at':DateTime.now().toUtc().toIso8601String()},
          where:'user_id = ? AND LOWER(main_category) = LOWER(?)',whereArgs:[userId,old]);
      }
    });
  }

  // ---------------------------------------------------------------------------
  // Garments (WRD-01, WRD-03, WRD-04, WRD-05, WRD-06, WRD-08)
  // ---------------------------------------------------------------------------

  /// Log a confirmed wear independently of manual laundry eligibility.
  /// Each successful operation atomically creates one event and increments
  /// the existing lifetime count. No same-day deduplication.
  Future<Garment> recordConfirmedWear(String id, {
    required String userId,
    DateTime? wornAt,
  }) async {
    final db = await _ensureDb();
    final now = DateTime.now().toUtc();
    final worn = (wornAt ?? now).toUtc();
    if (worn.isAfter(now)) {
      throw const AttireDatabaseException('A confirmed wear cannot be in the future.');
    }
    return db.transaction((txn) async {
      final rows = await txn.query('wardrobe_items',
          where: 'id = ? AND user_id = ? AND is_deleted = 0',
          whereArgs: [id, userId], limit: 1);
      if (rows.isEmpty) {
        throw const AttireDatabaseException('Garment not found.');
      }
      final garment = _garmentFromRow(rows.single);
      final previous = garment.lastWornDate;
      final lastWorn = previous == null || worn.isAfter(previous) ? worn : previous;
      final random = Random.secure();
      final suffix = List.generate(4, (_) => random.nextInt(1 << 30).toRadixString(36)).join('-');
      await txn.insert('attire_wear_events', {
        'id': 'wear-${now.microsecondsSinceEpoch}-$suffix',
        'user_id': userId,
        'garment_id': id,
        'garment_name': garment.name,
        'worn_at': worn.toIso8601String(),
        'created_at': now.toIso8601String(),
      });
      final updated = garment.copyWith(
        wearCount: garment.wearCount + 1,
        lastWornDate: lastWorn,
        updatedAt: now,
      );
      await txn.update('wardrobe_items', {
        'wear_count': updated.wearCount,
        'last_worn_date': lastWorn.toUtc().toIso8601String(),
        'updated_at': now.toIso8601String(),
      }, where: 'id = ? AND user_id = ? AND is_deleted = 0',
         whereArgs: [id, userId]);
      return updated;
    });
  }

  Future<List<DateTime>> listConfirmedWears(String id, {required String userId}) async {
    final db = await _ensureDb();
    final rows = await db.query('attire_wear_events',
      columns: ['worn_at'],
      where: 'garment_id = ? AND user_id = ?',
      whereArgs: [id, userId],
      orderBy: 'worn_at DESC, created_at DESC');
    return rows.map((row) => DateTime.parse(row['worn_at'] as String)).toList();
  }

  /// Standalone Night 1 UI used tess_user while its repository used
  /// tess_default_user. Only adopt this known unauthenticated legacy alias.
  Future<void> adoptLegacyLocalGarments() async {
    final db = await _ensureDb();
    await db.update('wardrobe_items', {'user_id': 'tess_default_user'},
        where: 'user_id = ?', whereArgs: ['tess_user']);
  }

  Future<int> importMissingGarments(List<Garment> garments) async {
    final db = await _ensureDb();
    return db.transaction((txn) async {
      var count = 0;
      for (final garment in garments) {
        final existing = await txn.query('wardrobe_items', columns: ['id'],
            where: 'id = ?', whereArgs: [garment.id], limit: 1);
        if (existing.isNotEmpty) continue;
        await txn.insert('wardrobe_items', _garmentToRow(garment, isDeleted: false));
        count++;
      }
      return count;
    });
  }

  Future<Garment> upsertGarment(Garment garment) async {
    final db = await _ensureDb();
    await db.insert(
      'wardrobe_items',
      _garmentToRow(garment, isDeleted: false),
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
    return garment;
  }

  Future<int> upsertGarments(List<Garment> garments) async {
    if (garments.isEmpty) return 0;
    final db = await _ensureDb();
    await db.transaction((txn) async {
      for (final g in garments) {
        await txn.insert(
          'wardrobe_items',
          _garmentToRow(g, isDeleted: false),
          conflictAlgorithm: ConflictAlgorithm.replace,
        );
      }
    });
    return garments.length;
  }

  Future<Garment?> getGarmentById(String id, {String? userId}) async {
    final db = await _ensureDb();
    final where = userId != null
        ? 'id = ? AND user_id = ? AND is_deleted = 0'
        : 'id = ? AND is_deleted = 0';
    final args = userId != null ? <Object?>[id, userId] : <Object?>[id];
    final rows = await db.query(
      'wardrobe_items',
      where: where,
      whereArgs: args,
      limit: 1,
    );
    if (rows.isEmpty) return null;
    return _garmentFromRow(rows.first);
  }

  Future<List<Garment>> getGarments({
    String? userId,
    String? category,
    String? subcategory,
    LaundryStatus? laundryStatus,
    bool? favoritesOnly,
    String? search,
    String? sortBy,
    String? sortOrder,
    int? page,
    int? limit,
  }) async {
    final db = await _ensureDb();
    final clauses = <String>['is_deleted = 0'];
    final args = <Object?>[];

    if (userId != null && userId.isNotEmpty) {
      clauses.add('user_id = ?');
      args.add(userId);
    }
    if (category != null && category.trim().isNotEmpty) {
      clauses.add('LOWER(main_category) = LOWER(?)');
      args.add(category.trim());
    }
    if (subcategory != null && subcategory.trim().isNotEmpty) {
      clauses.add('LOWER(subcategory) = LOWER(?)');
      args.add(subcategory.trim());
    }
    if (laundryStatus != null) {
      clauses.add('laundry_status = ?');
      args.add(laundryStatus.value);
    }
    if (favoritesOnly == true) {
      clauses.add('is_favorite = 1');
    }
    if (search != null && search.trim().isNotEmpty) {
      final pattern = '%${search.trim().toLowerCase()}%';
      clauses.add('''(
        LOWER(name) LIKE ? OR
        LOWER(id) LIKE ? OR
        LOWER(main_category) LIKE ? OR
        LOWER(COALESCE(subcategory, '')) LIKE ? OR
        LOWER(primary_color) LIKE ? OR
        LOWER(COALESCE(brand, '')) LIKE ? OR
        LOWER(COALESCE(pattern, '')) LIKE ?
      )''');
      for (var i = 0; i < 7; i++) {
        args.add(pattern);
      }
    }

    final isAsc = sortOrder?.toLowerCase() == 'asc';
    final dir = isAsc ? 'ASC' : 'DESC';
    String orderColumn;
    switch (sortBy) {
      case 'name':
        orderColumn = 'name COLLATE NOCASE $dir, id ASC';
        break;
      case 'updated_at':
        orderColumn = 'updated_at $dir, id ASC';
        break;
      case 'created_at':
      default:
        orderColumn = 'created_at $dir, id ASC';
        break;
    }

    int? offset;
    if (limit != null && page != null && page > 0) {
      offset = (page - 1) * limit;
    }

    final rows = await db.query(
      'wardrobe_items',
      where: clauses.join(' AND '),
      whereArgs: args,
      orderBy: orderColumn,
      limit: limit,
      offset: offset,
    );
    return rows.map(_garmentFromRow).toList();
  }

  Future<bool> deleteGarment(
    String id, {
    String? userId,
    bool hardDelete = false,
  }) async {
    final db = await _ensureDb();
    final where = userId != null ? 'id = ? AND user_id = ?' : 'id = ?';
    final args = userId != null ? <Object?>[id, userId] : <Object?>[id];

    if (hardDelete) {
      final count = await db.delete(
        'wardrobe_items',
        where: where,
        whereArgs: args,
      );
      return count > 0;
    }

    final count = await db.update(
      'wardrobe_items',
      {
        'is_deleted': 1,
        'updated_at': DateTime.now().toUtc().toIso8601String(),
      },
      where: '$where AND is_deleted = 0',
      whereArgs: args,
    );
    return count > 0;
  }

  // ---------------------------------------------------------------------------
  // Dashboard Stats (WRD-09)
  // ---------------------------------------------------------------------------

  Future<WardrobeStats> getStats({String? userId}) async {
    final db = await _ensureDb();
    final where =
        userId != null ? 'is_deleted = 0 AND user_id = ?' : 'is_deleted = 0';
    final args = userId != null ? <Object?>[userId] : null;
    final rows = await db.rawQuery('''
      SELECT
        COUNT(*) AS total_garments,
        SUM(CASE WHEN laundry_status = 'CLEAN' THEN 1 ELSE 0 END) AS clean_count,
        SUM(CASE WHEN laundry_status = 'WORN' THEN 1 ELSE 0 END) AS worn_count,
        SUM(CASE WHEN laundry_status IN ('WASHING', 'DRYING') THEN 1 ELSE 0 END) AS in_laundry_count,
        SUM(CASE WHEN laundry_status = 'STORED' THEN 1 ELSE 0 END) AS stored_count,
        SUM(CASE WHEN laundry_status IS NULL THEN 1 ELSE 0 END) AS unassigned_count
      FROM wardrobe_items
      WHERE $where
    ''', args);

    if (rows.isEmpty) return const WardrobeStats();
    final row = rows.first;
    return WardrobeStats(
      totalGarments: (row['total_garments'] as num?)?.toInt() ?? 0,
      cleanCount: (row['clean_count'] as num?)?.toInt() ?? 0,
      wornCount: (row['worn_count'] as num?)?.toInt() ?? 0,
      inLaundryCount: (row['in_laundry_count'] as num?)?.toInt() ?? 0,
      storedCount: (row['stored_count'] as num?)?.toInt() ?? 0,
      unassignedCount: (row['unassigned_count'] as num?)?.toInt() ?? 0,
    );
  }

  // ---------------------------------------------------------------------------
  // Image Reference Safety (WRD-02, WRD-04)
  // ---------------------------------------------------------------------------

  /// Returns how many active garments still reference [imageRef].
  Future<int> countImageReferences(
    String imageRef, {
    String? excludeGarmentId,
  }) async {
    if (imageRef.trim().isEmpty) return 0;
    final db = await _ensureDb();
    final clauses = <String>[
      'is_deleted = 0',
      '(original_image_ref = ? OR processed_image_ref = ? OR thumbnail_ref = ?)',
    ];
    final args = <Object?>[imageRef, imageRef, imageRef];
    if (excludeGarmentId != null) {
      clauses.add('id != ?');
      args.add(excludeGarmentId);
    }
    final rows = await db.rawQuery(
      'SELECT COUNT(*) AS cnt FROM wardrobe_items WHERE ${clauses.join(' AND ')}',
      args,
    );
    if (rows.isEmpty) return 0;
    return (rows.first['cnt'] as num?)?.toInt() ?? 0;
  }

  // ---------------------------------------------------------------------------
  // Row Mapping Helpers
  // ---------------------------------------------------------------------------

  Map<String, Object?> _garmentToRow(Garment g, {required bool isDeleted}) {
    return {
      'id': g.id,
      'user_id': g.userId,
      'name': g.name,
      'main_category': g.mainCategory,
      'subcategory': g.subcategory,
      'original_image_ref': g.originalImageRef,
      'processed_image_ref': g.processedImageRef,
      'thumbnail_ref': g.thumbnailRef,
      'primary_color': g.primaryColor,
      'secondary_colors_json': jsonEncode(g.secondaryColors),
      'pattern': g.pattern,
      'fabric_material': g.fabricMaterial,
      'neckline': g.neckline,
      'sleeve_length': g.sleeveLength,
      'fit': g.fit,
      'silhouette': g.silhouette,
      'garment_length': g.garmentLength,
      'size': g.size,
      'brand': g.brand,
      'purchase_date': g.purchaseDate?.toIso8601String(),
      'purchase_price': g.purchasePrice,
      'occasions_json': jsonEncode(g.occasions),
      'seasons_json': jsonEncode(g.seasons),
      'laundry_status': g.laundryStatus?.value,
      'is_favorite': g.isFavorite ? 1 : 0,
      'notes': g.notes,
      'wear_count': g.wearCount,
      'wash_count': g.washCount,
      'last_worn_date': g.lastWornDate?.toIso8601String(),
      'last_washed_date': g.lastWashedDate?.toIso8601String(),
      'active_batch_id': g.activeBatchId,
      'is_deleted': isDeleted ? 1 : 0,
      'created_at': g.createdAt.toIso8601String(),
      'updated_at': g.updatedAt.toIso8601String(),
    };
  }

  Garment _garmentFromRow(Map<String, Object?> row) {
    return Garment(
      id: row['id'] as String? ?? '',
      userId: row['user_id'] as String? ?? '',
      name: row['name'] as String? ?? 'Untitled Garment',
      mainCategory: row['main_category'] as String? ?? 'Tops',
      subcategory: row['subcategory'] as String?,
      originalImageRef: row['original_image_ref'] as String?,
      processedImageRef: row['processed_image_ref'] as String?,
      thumbnailRef: row['thumbnail_ref'] as String?,
      primaryColor: row['primary_color'] as String? ?? 'Unknown',
      secondaryColors: _decodeStringList(row['secondary_colors_json']),
      pattern: row['pattern'] as String?,
      fabricMaterial: row['fabric_material'] as String?,
      neckline: row['neckline'] as String?,
      sleeveLength: row['sleeve_length'] as String?,
      fit: row['fit'] as String?,
      silhouette: row['silhouette'] as String?,
      garmentLength: row['garment_length'] as String?,
      size: row['size'] as String?,
      brand: row['brand'] as String?,
      purchaseDate: _parseDate(row['purchase_date']),
      purchasePrice: (row['purchase_price'] as num?)?.toDouble(),
      occasions: _decodeStringList(row['occasions_json']),
      seasons: _decodeStringList(row['seasons_json']),
      laundryStatus: LaundryStatus.fromString(row['laundry_status'] as String?),
      isFavorite: (row['is_favorite'] as num?)?.toInt() == 1,
      notes: row['notes'] as String?,
      wearCount: (row['wear_count'] as num?)?.toInt() ?? 0,
      washCount: (row['wash_count'] as num?)?.toInt() ?? 0,
      lastWornDate: _parseDate(row['last_worn_date']),
      lastWashedDate: _parseDate(row['last_washed_date']),
      activeBatchId: row['active_batch_id'] as String?,
      createdAt: _parseDate(row['created_at']) ?? DateTime.now(),
      updatedAt: _parseDate(row['updated_at']) ?? DateTime.now(),
    );
  }

  WardrobeCategory _categoryFromRow(Map<String, Object?> row) {
    return WardrobeCategory(
      id: row['id'] as String? ?? '',
      name: row['name'] as String? ?? '',
      iconName: row['icon_name'] as String?,
      parentCategoryId: row['parent_category_id'] as String?,
      subcategories: _decodeStringList(row['subcategories_json']),
      orderIndex: (row['order_index'] as num?)?.toInt() ?? 0,
    );
  }

  List<String> _decodeStringList(Object? raw) {
    if (raw == null) return const [];
    try {
      final decoded = jsonDecode(raw.toString());
      if (decoded is List) {
        return decoded.map((e) => e.toString()).toList();
      }
    } catch (_) {}
    return const [];
  }

  DateTime? _parseDate(Object? raw) {
    if (raw == null) return null;
    return DateTime.tryParse(raw.toString());
  }
}
