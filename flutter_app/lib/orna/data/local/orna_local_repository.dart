import 'package:decimal/decimal.dart';
import 'package:sqflite/sqflite.dart';

import '../../domain/models/orna_category.dart';
import '../../domain/models/orna_dashboard_summary.dart';
import '../../domain/models/orna_gemstone_details.dart';
import '../../domain/models/orna_item.dart';
import '../../domain/models/orna_metal_details.dart';
import '../../domain/models/orna_photo.dart';
import '../../utils/orna_formatter.dart';
import 'orna_database.dart';
import 'orna_database_schema.dart';
import 'orna_photo_storage.dart';

/// Input payload for optional metal details during item creation or editing.
class OrnaMetalInput {
  final String metalType;
  final String? purity;
  final double? weightGrams;
  final String? hallmark;
  final String? finish;
  final String? notes;

  const OrnaMetalInput({
    required this.metalType,
    this.purity,
    this.weightGrams,
    this.hallmark,
    this.finish,
    this.notes,
  });
}

/// Input payload for optional gemstone details during item creation or editing.
class OrnaGemstoneInput {
  final String stoneType;
  final String? cut;
  final double? caratWeight;
  final String? color;
  final String? clarity;
  final int? stoneCount;
  final String? setting;
  final String? notes;

  const OrnaGemstoneInput({
    required this.stoneType,
    this.cut,
    this.caratWeight,
    this.color,
    this.clarity,
    this.stoneCount,
    this.setting,
    this.notes,
  });
}

/// Validation exception for Orna domain/repository operations.
class OrnaValidationException implements Exception {
  final String message;
  const OrnaValidationException(this.message);

  @override
  String toString() => message;
}

/// Local-first SQLite repository for all Orna Night 1 operations.
class OrnaLocalRepository {
  final OrnaDatabase _db;
  final OrnaPhotoStorage _photoStorage;
  final String userId;
  int _idSeq = 0;

  OrnaLocalRepository({
    required OrnaDatabase database,
    OrnaPhotoStorage? photoStorage,
    this.userId = 'local-user',
  })  : _db = database,
        _photoStorage = photoStorage ?? OrnaPhotoStorage();

  String _nowIso() => DateTime.now().toUtc().toIso8601String();

  String _nextId(String prefix) {
    _idSeq += 1;
    final micros = DateTime.now().microsecondsSinceEpoch;
    return '${prefix}_${micros}_$_idSeq';
  }

  String? _trimOrNull(String? value) {
    if (value == null) return null;
    final trimmed = value.trim();
    return trimmed.isEmpty ? null : trimmed;
  }

  void _validateMetalInput(OrnaMetalInput metal) {
    if (metal.metalType.trim().isEmpty) {
      throw const OrnaValidationException(
          'Metal type is required when adding metal details.');
    }
    if (metal.weightGrams != null && metal.weightGrams! < 0) {
      throw const OrnaValidationException('Metal weight cannot be negative.');
    }
  }

  void _validateGemstoneInput(OrnaGemstoneInput gem) {
    if (gem.stoneType.trim().isEmpty) {
      throw const OrnaValidationException(
          'Gemstone type is required when adding gemstone details.');
    }
    if (gem.caratWeight != null && gem.caratWeight! < 0) {
      throw const OrnaValidationException(
          'Gemstone carat weight cannot be negative.');
    }
    if (gem.stoneCount != null && gem.stoneCount! <= 0) {
      throw const OrnaValidationException(
          'Stone count must be greater than zero.');
    }
  }

  // ---------------------------------------------------------------------------
  // ORN-07: Categories
  // ---------------------------------------------------------------------------

  /// Idempotently seeds Orna's default categories if they do not exist for [userId].
  Future<void> seedDefaultCategories() async {
    final now = _nowIso();
    await _db.runInTransaction((txn) async {
      for (final def in OrnaDatabaseSchema.defaultCategories) {
        final name = def['name']! as String;
        final existing = await txn.query(
          'orna_categories',
          columns: ['id'],
          where: 'user_id = ? AND LOWER(name) = LOWER(?)',
          whereArgs: [userId, name],
          limit: 1,
        );
        if (existing.isEmpty) {
          await txn.insert(
            'orna_categories',
            {
              'id': '${def['id']}_$userId',
              'user_id': userId,
              'name': name,
              'icon_name': def['icon_name'],
              'is_default': 1,
              'order_index': def['order_index'],
              'is_deleted': 0,
              'created_at': now,
              'updated_at': now,
            },
            conflictAlgorithm: ConflictAlgorithm.ignore,
          );
        }
      }
    });
  }

  Future<List<OrnaCategory>> listCategories() async {
    final rows = await _db.database.query(
      'orna_categories',
      where: 'user_id = ? AND is_deleted = 0',
      whereArgs: [userId],
      orderBy: 'order_index ASC, name COLLATE NOCASE ASC',
    );
    return rows.map(OrnaCategory.fromMap).toList();
  }

  Future<OrnaCategory> createCategory(String name, {String? iconName}) async {
    final cleanName = name.trim();
    if (cleanName.isEmpty) {
      throw const OrnaValidationException('Category name cannot be empty.');
    }
    if (cleanName.length > 50) {
      throw const OrnaValidationException(
          'Category name must be 50 characters or fewer.');
    }

    final existing = await _db.database.query(
      'orna_categories',
      where: 'user_id = ? AND is_deleted = 0 AND LOWER(name) = LOWER(?)',
      whereArgs: [userId, cleanName],
      limit: 1,
    );
    if (existing.isNotEmpty) {
      throw OrnaValidationException('Category "$cleanName" already exists.');
    }

    final countRows = await _db.database.rawQuery(
      'SELECT COALESCE(MAX(order_index), 0) AS max_order FROM orna_categories WHERE user_id = ?',
      [userId],
    );
    final nextOrder = ((countRows.first['max_order'] as int?) ?? 0) + 1;
    final now = _nowIso();

    final category = OrnaCategory(
      id: _nextId('orna_cat'),
      userId: userId,
      name: cleanName,
      iconName: iconName ?? 'label_outline',
      isDefault: false,
      orderIndex: nextOrder,
      isDeleted: false,
      createdAt: now,
      updatedAt: now,
    );

    await _db.database.insert('orna_categories', category.toMap());
    return category;
  }

  Future<OrnaCategory> updateCategory(String categoryId, String newName) async {
    final cleanName = newName.trim();
    if (cleanName.isEmpty) {
      throw const OrnaValidationException('Category name cannot be empty.');
    }
    if (cleanName.length > 50) {
      throw const OrnaValidationException(
          'Category name must be 50 characters or fewer.');
    }

    final existing = await _db.database.query(
      'orna_categories',
      where: 'id = ? AND user_id = ? AND is_deleted = 0',
      whereArgs: [categoryId, userId],
      limit: 1,
    );
    if (existing.isEmpty) {
      throw const OrnaValidationException('Category not found.');
    }

    final duplicate = await _db.database.query(
      'orna_categories',
      where:
          'user_id = ? AND is_deleted = 0 AND LOWER(name) = LOWER(?) AND id != ?',
      whereArgs: [userId, cleanName, categoryId],
      limit: 1,
    );
    if (duplicate.isNotEmpty) {
      throw OrnaValidationException('Category "$cleanName" already exists.');
    }

    final now = _nowIso();
    await _db.database.update(
      'orna_categories',
      {'name': cleanName, 'updated_at': now},
      where: 'id = ? AND user_id = ?',
      whereArgs: [categoryId, userId],
    );

    return OrnaCategory.fromMap(existing.first)
        .copyWith(name: cleanName, updatedAt: now);
  }

  /// Soft-deletes a category and safely unlinks associated items (`category_id = NULL`)
  /// so no jewellery records are ever lost.
  Future<void> deleteCategory(String categoryId) async {
    final now = _nowIso();
    await _db.runInTransaction((txn) async {
      final rows = await txn.query(
        'orna_categories',
        where: 'id = ? AND user_id = ? AND is_deleted = 0',
        whereArgs: [categoryId, userId],
        limit: 1,
      );
      if (rows.isEmpty) {
        throw const OrnaValidationException('Category not found.');
      }

      await txn.update(
        'orna_items',
        {'category_id': null, 'updated_at': now},
        where: 'category_id = ? AND user_id = ?',
        whereArgs: [categoryId, userId],
      );

      await txn.update(
        'orna_categories',
        {'is_deleted': 1, 'updated_at': now},
        where: 'id = ? AND user_id = ?',
        whereArgs: [categoryId, userId],
      );
    });
  }

  // ---------------------------------------------------------------------------
  // ORN-02, ORN-03, ORN-04, ORN-05, ORN-06, ORN-08, ORN-09: Jewellery Items
  // ---------------------------------------------------------------------------

  Future<OrnaItem> createItem({
    required String name,
    String? categoryId,
    String? notes,
    String? purchaseDate,
    String? purchasePrice,
    String? estimatedValue,
    List<String> photoSourcePaths = const [],
    OrnaMetalInput? metalDetails,
    List<OrnaGemstoneInput> gemstoneDetails = const [],
  }) async {
    final cleanName = name.trim();
    if (cleanName.isEmpty) {
      throw const OrnaValidationException('Jewellery name is required.');
    }

    String? normalizedPrice;
    String? normalizedEstimated;
    try {
      normalizedPrice = OrnaFormatter.normalizeMonetaryInput(purchasePrice);
      normalizedEstimated =
          OrnaFormatter.normalizeMonetaryInput(estimatedValue);
    } on FormatException catch (e) {
      throw OrnaValidationException(e.message);
    }

    if (metalDetails != null) _validateMetalInput(metalDetails);
    for (final gem in gemstoneDetails) {
      _validateGemstoneInput(gem);
    }

    final cleanCatId = _trimOrNull(categoryId);
    if (cleanCatId != null) {
      final catCheck = await _db.database.query(
        'orna_categories',
        columns: ['id'],
        where: 'id = ? AND user_id = ? AND is_deleted = 0',
        whereArgs: [cleanCatId, userId],
        limit: 1,
      );
      if (catCheck.isEmpty) {
        throw const OrnaValidationException(
            'Selected category does not exist.');
      }
    }

    final itemId = _nextId('orna_item');
    final now = _nowIso();

    // Persist photo files into Orna's dedicated namespace before the DB transaction.
    final storedPhotos = <OrnaPhoto>[];
    for (var i = 0; i < photoSourcePaths.length; i++) {
      final photoId = _nextId('orna_photo');
      final destPath = await _photoStorage.savePhotoFile(photoSourcePaths[i],
          photoId: photoId);
      storedPhotos.add(
        OrnaPhoto(
          id: photoId,
          itemId: itemId,
          userId: userId,
          localPath: destPath,
          sortOrder: i,
          createdAt: now,
        ),
      );
    }

    await _db.runInTransaction((txn) async {
      await txn.insert('orna_items', {
        'id': itemId,
        'user_id': userId,
        'name': cleanName,
        'category_id': cleanCatId,
        'notes': _trimOrNull(notes),
        'purchase_date': _trimOrNull(purchaseDate),
        'purchase_price': normalizedPrice,
        'estimated_value': normalizedEstimated,
        'currency': 'INR',
        'is_deleted': 0,
        'created_at': now,
        'updated_at': now,
      });

      for (final photo in storedPhotos) {
        await txn.insert('orna_photos', photo.toMap());
      }

      if (metalDetails != null) {
        await txn.insert('orna_metal_details', {
          'id': _nextId('orna_metal'),
          'item_id': itemId,
          'user_id': userId,
          'metal_type': metalDetails.metalType.trim(),
          'purity': _trimOrNull(metalDetails.purity),
          'weight_grams': metalDetails.weightGrams,
          'hallmark': _trimOrNull(metalDetails.hallmark),
          'finish': _trimOrNull(metalDetails.finish),
          'notes': _trimOrNull(metalDetails.notes),
          'created_at': now,
          'updated_at': now,
        });
      }

      for (final gem in gemstoneDetails) {
        await txn.insert('orna_gemstone_details', {
          'id': _nextId('orna_gem'),
          'item_id': itemId,
          'user_id': userId,
          'stone_type': gem.stoneType.trim(),
          'cut': _trimOrNull(gem.cut),
          'carat_weight': gem.caratWeight,
          'color': _trimOrNull(gem.color),
          'clarity': _trimOrNull(gem.clarity),
          'stone_count': gem.stoneCount,
          'setting': _trimOrNull(gem.setting),
          'notes': _trimOrNull(gem.notes),
          'created_at': now,
          'updated_at': now,
        });
      }
    });

    final created = await getItemById(itemId);
    if (created == null) {
      throw const OrnaDatabaseException('Created item could not be reloaded.');
    }
    return created;
  }

  Future<OrnaItem?> getItemById(String itemId) async {
    final rows = await _db.database.rawQuery(
      '''
      SELECT i.*, c.name AS category_name
      FROM orna_items i
      LEFT JOIN orna_categories c ON c.id = i.category_id AND c.is_deleted = 0
      WHERE i.id = ? AND i.user_id = ? AND i.is_deleted = 0
      LIMIT 1
      ''',
      [itemId, userId],
    );
    if (rows.isEmpty) return null;
    return _hydrateItem(rows.first);
  }

  Future<List<OrnaItem>> listItems({String? categoryId}) async {
    final whereParts = ['i.user_id = ?', 'i.is_deleted = 0'];
    final args = <Object?>[userId];
    if (categoryId != null && categoryId.isNotEmpty) {
      if (categoryId == 'UNCATEGORIZED') {
        whereParts.add('i.category_id IS NULL');
      } else {
        whereParts.add('i.category_id = ?');
        args.add(categoryId);
      }
    }

    final rows = await _db.database.rawQuery(
      '''
      SELECT i.*, c.name AS category_name
      FROM orna_items i
      LEFT JOIN orna_categories c ON c.id = i.category_id AND c.is_deleted = 0
      WHERE ${whereParts.join(' AND ')}
      ORDER BY i.updated_at DESC, i.created_at DESC
      ''',
      args,
    );

    final items = <OrnaItem>[];
    for (final row in rows) {
      items.add(await _hydrateItem(row));
    }
    return items;
  }

  Future<OrnaItem> _hydrateItem(Map<String, Object?> row) async {
    final itemId = row['id']! as String;
    final photoRows = await _db.database.query(
      'orna_photos',
      where: 'item_id = ? AND user_id = ? AND is_deleted = 0',
      whereArgs: [itemId, userId],
      orderBy: 'sort_order ASC, created_at ASC',
    );
    final metalRows = await _db.database.query(
      'orna_metal_details',
      where: 'item_id = ? AND user_id = ?',
      whereArgs: [itemId, userId],
      limit: 1,
    );
    final gemRows = await _db.database.query(
      'orna_gemstone_details',
      where: 'item_id = ? AND user_id = ?',
      whereArgs: [itemId, userId],
      orderBy: 'created_at ASC',
    );

    return OrnaItem.fromMap(
      row,
      categoryName: row['category_name'] as String?,
      photos: photoRows.map(OrnaPhoto.fromMap).toList(),
      metalDetails: metalRows.isNotEmpty
          ? OrnaMetalDetails.fromMap(metalRows.first)
          : null,
      gemstoneDetails: gemRows.map(OrnaGemstoneDetails.fromMap).toList(),
    );
  }

  /// Updates an existing jewellery item while preserving its stable ID and
  /// any existing photos not explicitly marked for removal.
  Future<OrnaItem> updateItem({
    required String itemId,
    required String name,
    String? categoryId,
    String? notes,
    String? purchaseDate,
    String? purchasePrice,
    String? estimatedValue,
    List<String> newPhotoSourcePaths = const [],
    List<String> removePhotoIds = const [],
    bool clearMetalDetails = false,
    OrnaMetalInput? metalDetails,
    bool replaceGemstones = false,
    List<OrnaGemstoneInput> gemstoneDetails = const [],
  }) async {
    final existing = await getItemById(itemId);
    if (existing == null) {
      throw const OrnaValidationException('Jewellery item not found.');
    }

    final cleanName = name.trim();
    if (cleanName.isEmpty) {
      throw const OrnaValidationException('Jewellery name is required.');
    }

    String? normalizedPrice;
    String? normalizedEstimated;
    try {
      normalizedPrice = OrnaFormatter.normalizeMonetaryInput(purchasePrice);
      normalizedEstimated =
          OrnaFormatter.normalizeMonetaryInput(estimatedValue);
    } on FormatException catch (e) {
      throw OrnaValidationException(e.message);
    }

    if (metalDetails != null) _validateMetalInput(metalDetails);
    for (final gem in gemstoneDetails) {
      _validateGemstoneInput(gem);
    }

    final cleanCatId = _trimOrNull(categoryId);
    final now = _nowIso();

    // Save new photo files into Orna storage before DB transaction.
    final addedPhotos = <OrnaPhoto>[];
    final startingOrder = existing.photos.length;
    for (var i = 0; i < newPhotoSourcePaths.length; i++) {
      final photoId = _nextId('orna_photo');
      final destPath = await _photoStorage.savePhotoFile(newPhotoSourcePaths[i],
          photoId: photoId);
      addedPhotos.add(
        OrnaPhoto(
          id: photoId,
          itemId: itemId,
          userId: userId,
          localPath: destPath,
          sortOrder: startingOrder + i,
          createdAt: now,
        ),
      );
    }

    final pathsToPotentiallyDelete = <String>[];

    await _db.runInTransaction((txn) async {
      await txn.update(
        'orna_items',
        {
          'name': cleanName,
          'category_id': cleanCatId,
          'notes': _trimOrNull(notes),
          'purchase_date': _trimOrNull(purchaseDate),
          'purchase_price': normalizedPrice,
          'estimated_value': normalizedEstimated,
          'updated_at': now,
        },
        where: 'id = ? AND user_id = ? AND is_deleted = 0',
        whereArgs: [itemId, userId],
      );

      for (final photoId in removePhotoIds) {
        final photoRows = await txn.query(
          'orna_photos',
          columns: ['local_path'],
          where: 'id = ? AND item_id = ? AND user_id = ? AND is_deleted = 0',
          whereArgs: [photoId, itemId, userId],
          limit: 1,
        );
        if (photoRows.isNotEmpty) {
          pathsToPotentiallyDelete
              .add(photoRows.first['local_path']! as String);
        }
        await txn.update(
          'orna_photos',
          {'is_deleted': 1},
          where: 'id = ? AND item_id = ? AND user_id = ?',
          whereArgs: [photoId, itemId, userId],
        );
      }

      for (final photo in addedPhotos) {
        await txn.insert('orna_photos', photo.toMap());
      }

      if (clearMetalDetails) {
        await txn.delete(
          'orna_metal_details',
          where: 'item_id = ? AND user_id = ?',
          whereArgs: [itemId, userId],
        );
      } else if (metalDetails != null) {
        final existingMetal = await txn.query(
          'orna_metal_details',
          columns: ['id', 'created_at'],
          where: 'item_id = ? AND user_id = ?',
          whereArgs: [itemId, userId],
          limit: 1,
        );
        if (existingMetal.isEmpty) {
          await txn.insert('orna_metal_details', {
            'id': _nextId('orna_metal'),
            'item_id': itemId,
            'user_id': userId,
            'metal_type': metalDetails.metalType.trim(),
            'purity': _trimOrNull(metalDetails.purity),
            'weight_grams': metalDetails.weightGrams,
            'hallmark': _trimOrNull(metalDetails.hallmark),
            'finish': _trimOrNull(metalDetails.finish),
            'notes': _trimOrNull(metalDetails.notes),
            'created_at': now,
            'updated_at': now,
          });
        } else {
          await txn.update(
            'orna_metal_details',
            {
              'metal_type': metalDetails.metalType.trim(),
              'purity': _trimOrNull(metalDetails.purity),
              'weight_grams': metalDetails.weightGrams,
              'hallmark': _trimOrNull(metalDetails.hallmark),
              'finish': _trimOrNull(metalDetails.finish),
              'notes': _trimOrNull(metalDetails.notes),
              'updated_at': now,
            },
            where: 'item_id = ? AND user_id = ?',
            whereArgs: [itemId, userId],
          );
        }
      }

      if (replaceGemstones) {
        await txn.delete(
          'orna_gemstone_details',
          where: 'item_id = ? AND user_id = ?',
          whereArgs: [itemId, userId],
        );
        for (final gem in gemstoneDetails) {
          await txn.insert('orna_gemstone_details', {
            'id': _nextId('orna_gem'),
            'item_id': itemId,
            'user_id': userId,
            'stone_type': gem.stoneType.trim(),
            'cut': _trimOrNull(gem.cut),
            'carat_weight': gem.caratWeight,
            'color': _trimOrNull(gem.color),
            'clarity': _trimOrNull(gem.clarity),
            'stone_count': gem.stoneCount,
            'setting': _trimOrNull(gem.setting),
            'notes': _trimOrNull(gem.notes),
            'created_at': now,
            'updated_at': now,
          });
        }
      }
    });

    // Clean up orphaned photo files only when no active row still references them.
    for (final path in pathsToPotentiallyDelete) {
      await _deleteFileIfUnreferenced(path);
    }

    final updated = await getItemById(itemId);
    if (updated == null) {
      throw const OrnaDatabaseException('Updated item could not be reloaded.');
    }
    return updated;
  }

  /// Soft-deletes a jewellery item and marks its photos deleted, removing
  /// local photo files only if no other active photo record references them.
  /// One atomic wear event can contain multiple pieces. Item names are
  /// snapshots so the history survives edits and soft deletion.
  Future<void> recordWear(List<String> itemIds, {DateTime? wornAt}) async {
    final ids = itemIds.toSet();
    if (ids.isEmpty) throw const OrnaValidationException('Select at least one piece.');
    final now = DateTime.now().toUtc();
    final worn = (wornAt ?? now).toUtc();
    if (worn.isAfter(now)) {
      throw const OrnaValidationException('A confirmed wear cannot be in the future.');
    }
    final eventId = _nextId('wear');
    await _db.runInTransaction((txn) async {
      for (final id in ids) {
        final rows = await txn.query('orna_items',
            columns: ['name'],
            where: 'id = ? AND user_id = ? AND is_deleted = 0',
            whereArgs: [id, userId], limit: 1);
        if (rows.isEmpty) {
          throw const OrnaValidationException('An item no longer exists in your collection.');
        }
        await txn.insert('orna_wear_events', {
          'event_id': eventId,
          'user_id': userId,
          'item_id': id,
          'item_name': rows.single['name'],
          'worn_at': worn.toIso8601String(),
          'created_at': now.toIso8601String(),
        });
      }
    });
  }

  Future<List<Map<String, Object?>>> listWearHistory({String? itemId}) async {
    return _db.database.query('orna_wear_events',
      where: itemId == null ? 'user_id = ?' : 'user_id = ? AND item_id = ?',
      whereArgs: itemId == null ? [userId] : [userId, itemId],
      orderBy: 'worn_at DESC, created_at DESC, item_name ASC');
  }

  /// Correct a logged occasion as a group (including all pieces worn together).
  Future<void> updateWearDate(String eventId, DateTime date) async {
    if (date.isAfter(DateTime.now())) {
      throw const OrnaValidationException('A confirmed wear cannot be in the future.');
    }
    final updated = await _db.database.update('orna_wear_events',
      {'worn_at': date.toUtc().toIso8601String()},
      where: 'event_id = ? AND user_id = ?', whereArgs: [eventId, userId]);
    if (updated == 0) throw const OrnaValidationException('Wear event not found.');
  }

  Future<void> undoWear(String eventId) async {
    final deleted = await _db.database.delete('orna_wear_events',
      where: 'event_id = ? AND user_id = ?', whereArgs: [eventId, userId]);
    if (deleted == 0) throw const OrnaValidationException('Wear event not found.');
  }

  Future<void> deleteItem(String itemId) async {
    final now = _nowIso();
    final candidatePaths = <String>[];

    final deleted = await _db.runInTransaction((txn) async {
      final rows = await txn.query(
        'orna_items',
        columns: ['id'],
        where: 'id = ? AND user_id = ? AND is_deleted = 0',
        whereArgs: [itemId, userId],
        limit: 1,
      );
      if (rows.isEmpty) {
        return false;
      }

      final photoRows = await txn.query(
        'orna_photos',
        columns: ['local_path'],
        where: 'item_id = ? AND user_id = ? AND is_deleted = 0',
        whereArgs: [itemId, userId],
      );
      for (final p in photoRows) {
        candidatePaths.add(p['local_path']! as String);
      }

      await txn.update(
        'orna_photos',
        {'is_deleted': 1},
        where: 'item_id = ? AND user_id = ?',
        whereArgs: [itemId, userId],
      );

      await txn.update(
        'orna_items',
        {'is_deleted': 1, 'updated_at': now},
        where: 'id = ? AND user_id = ?',
        whereArgs: [itemId, userId],
      );
      return true;
    });

    if (!deleted) {
      throw const OrnaValidationException(
          'Jewellery item not found or already deleted.');
    }

    for (final path in candidatePaths) {
      await _deleteFileIfUnreferenced(path);
    }
  }

  Future<void> _deleteFileIfUnreferenced(String localPath) async {
    final refs = await _db.database.rawQuery(
      'SELECT COUNT(*) AS cnt FROM orna_photos WHERE local_path = ? AND is_deleted = 0',
      [localPath],
    );
    final count = (refs.first['cnt'] as int?) ?? 0;
    if (count == 0) {
      await _photoStorage.deletePhotoFileIfOrphaned(localPath);
    }
  }

  // ---------------------------------------------------------------------------
  // ORN-01: Jewellery Dashboard Summary
  // ---------------------------------------------------------------------------

  Future<OrnaDashboardSummary> getDashboardSummary() async {
    final items = await listItems();
    if (items.isEmpty) {
      return OrnaDashboardSummary.empty;
    }

    // Category-wise counts (preserving category order, plus Uncategorized if any)
    final catMap = <String, OrnaCategoryCount>{};
    var uncategorizedCount = 0;
    var purchaseCount = 0;
    var purchaseTotal = Decimal.zero;
    var estimatedCount = 0;
    var estimatedTotal = Decimal.zero;
    var photosCount = 0;
    var gemstonesCount = 0;

    final metalCounts = <String, int>{};
    final metalWeights = <String, double>{};

    for (final item in items) {
      if (item.categoryId != null && item.categoryName != null) {
        final key = item.categoryId!;
        final existing = catMap[key];
        catMap[key] = OrnaCategoryCount(
          categoryId: item.categoryId,
          categoryName: item.categoryName!,
          count: (existing?.count ?? 0) + 1,
        );
      } else {
        uncategorizedCount += 1;
      }

      if (item.purchasePrice != null) {
        final p = Decimal.tryParse(item.purchasePrice!);
        if (p != null) {
          purchaseCount += 1;
          purchaseTotal += p;
        }
      }

      if (item.estimatedValue != null) {
        final e = Decimal.tryParse(item.estimatedValue!);
        if (e != null) {
          estimatedCount += 1;
          estimatedTotal += e;
        }
      }

      if (item.photos.isNotEmpty) {
        photosCount += 1;
      }

      if (item.gemstoneDetails.isNotEmpty) {
        gemstonesCount += 1;
      }

      if (item.metalDetails != null) {
        final mType = item.metalDetails!.metalType;
        metalCounts[mType] = (metalCounts[mType] ?? 0) + 1;
        if (item.metalDetails!.weightGrams != null) {
          metalWeights[mType] =
              (metalWeights[mType] ?? 0.0) + item.metalDetails!.weightGrams!;
        }
      }
    }

    final categoryCounts = catMap.values.toList()
      ..sort((a, b) => b.count.compareTo(a.count));
    if (uncategorizedCount > 0) {
      categoryCounts.add(
        OrnaCategoryCount(
          categoryId: 'UNCATEGORIZED',
          categoryName: 'Uncategorized',
          count: uncategorizedCount,
        ),
      );
    }

    final metalSummaries = metalCounts.entries.map((entry) {
      return OrnaMetalSummary(
        metalType: entry.key,
        itemCount: entry.value,
        totalWeightGrams: metalWeights[entry.key],
      );
    }).toList()
      ..sort((a, b) => b.itemCount.compareTo(a.itemCount));

    return OrnaDashboardSummary(
      totalItems: items.length,
      categoryCounts: categoryCounts,
      itemsWithPurchasePriceCount: purchaseCount,
      totalPurchaseValue: purchaseCount > 0
          ? purchaseTotal.toDouble().toStringAsFixed(2)
          : null,
      itemsWithEstimatedValueCount: estimatedCount,
      totalEstimatedValue: estimatedCount > 0
          ? estimatedTotal.toDouble().toStringAsFixed(2)
          : null,
      metalSummaries: metalSummaries,
      itemsWithPhotosCount: photosCount,
      itemsWithGemstonesCount: gemstonesCount,
      recentItems: items.take(5).toList(),
    );
  }
}