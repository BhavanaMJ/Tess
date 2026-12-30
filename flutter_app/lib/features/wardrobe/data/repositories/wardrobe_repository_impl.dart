import '../local/attire_local_outfit_repository.dart';
import '../local/attire_local_laundry_repository.dart';
import '../../domain/repositories/laundry_repository.dart';
import 'dart:io';
import 'package:flutter/foundation.dart';
import '../../../../core/auth/auth_service.dart';
import '../../domain/entities/category.dart';
import '../../domain/entities/garment.dart';
import '../../domain/entities/laundry_status.dart';
import '../../domain/entities/wardrobe_stats.dart';
import '../../domain/repositories/wardrobe_repository.dart';
import '../local/attire_image_storage.dart';
import '../local/attire_local_data_source.dart';
import '../models/garment_model.dart';
import '../services/wardrobe_api_service.dart';

/// Concrete Implementation of WardrobeRepository.
///
/// Supports persistent local SQLite storage via [AttireLocalDataSource] for
/// offline-first reliability across restarts, while preserving FastAPI
/// `/api/v1/wardrobe/...` integration when online.
/// Falls back to an in-memory map only on platforms/test harnesses where
/// `sqflite` is unavailable (e.g., Web or uninitialized VM widget tests).
class WardrobeRepositoryImpl implements WardrobeRepository, AttireWearRepository {
  final WardrobeApiService _apiService;
  final AuthService _authService;
  final AttireLocalDataSource _localDataSource;
  final AttireImageStorage _imageStorage;
  final bool _useLocalOnly;
  bool get _strictHosted => !_useLocalOnly && const bool.fromEnvironment('TESS_HOSTED_ATTIRE');
  void _requireHostedSession() {
    if (_strictHosted && !_authService.isAuthenticated) throw StateError('Sign in to hosted Attire.');
  }
  void _validateHostedImages(Garment garment) {
    if (_strictHosted && [garment.originalImageRef,garment.processedImageRef,garment.thumbnailRef]
        .whereType<String>().any(AttireImageStorage.isLocalFileRef)) {
      throw StateError('Hosted garment photos must be uploaded first; local file references cannot be shared.');
    }
  }


  // Ephemeral fallback cache used only if SQLite cannot be opened (e.g., Web/VM tests without FFI)
  final Map<String, Garment> _localCache = {};
  final Map<String, WardrobeCategory> _categoryCache = {};
  bool _sqliteAvailable = true;
  bool _legacyAliasAdopted = false;

  WardrobeRepositoryImpl({
    WardrobeApiService? apiService,
    AuthService? authService,
    AttireLocalDataSource? localDataSource,
    AttireImageStorage? imageStorage,
    bool useLocalOnly = false,
  })  : _apiService = apiService ?? WardrobeApiService(),
        _authService = authService ?? AuthService(),
        _localDataSource = localDataSource ?? AttireLocalDataSource(),
        _imageStorage = imageStorage ?? const AttireImageStorage(),
        _useLocalOnly = useLocalOnly;

  String get _currentUserId =>
      _authService.currentUser?.id ?? 'tess_default_user';

  @override
  bool get canLogConfirmedWear => _useLocalOnly;

  bool get supportsCustomCategories => _useLocalOnly;
  Future<void> manageCustomCategory({String? id,String? name,bool remove=false}) async {
    if (!_useLocalOnly || !await _ensureSqlite()) throw StateError('Local categories unavailable');
    await _localDataSource.manageCustomCategory(_currentUserId,id:id,name:name,remove:remove);
    _categoryCache.clear();
    _localCache.clear();
  }

  AttireLocalOutfitRepository? get standaloneOutfitRepository => _useLocalOnly
      ? AttireLocalOutfitRepository(_localDataSource, _currentUserId) : null;

  LaundryRepository? get standaloneLaundryRepository => _useLocalOnly
      ? AttireLocalLaundryRepository(_localDataSource, _currentUserId) : null;

  @override
  Future<Garment> recordConfirmedWear(String garmentId) async {
    if (!_useLocalOnly || !await _ensureSqlite()) {
      throw StateError('Confirmed wear logging requires the standalone persistent Attire database.');
    }
    final updated = await _localDataSource.recordConfirmedWear(
      garmentId, userId: _currentUserId,
    );
    _localCache[garmentId] = updated;
    return updated;
  }

  @override
  Future<List<DateTime>> listConfirmedWears(String garmentId) async {
    if (!_useLocalOnly || !await _ensureSqlite()) {
      throw StateError('Persistent wear history is unavailable.');
    }
    return _localDataSource.listConfirmedWears(garmentId, userId: _currentUserId);
  }

  Future<bool> _ensureSqlite() async {
    _requireHostedSession();
    if (_strictHosted) return false;
    if (kIsWeb || !_sqliteAvailable) return false;
    if (_localDataSource.isInitialized) {
      await _adoptLegacyAliasIfNeeded();
      return true;
    }
    // In Flutter widget tests without an injected/initialized FFI data source,
    // platform channels like path_provider hang in fake-async zones.
    if (Platform.environment.containsKey('FLUTTER_TEST')) {
      _sqliteAvailable = false;
      return false;
    }
    try {
      await _localDataSource.initialize();
      await _adoptLegacyAliasIfNeeded();
      return true;
    } catch (e) {
      debugPrint(
          '[WardrobeRepo] SQLite unavailable, using memory fallback: $e');
      _sqliteAvailable = false;
      return false;
    }
  }

  Future<void> _adoptLegacyAliasIfNeeded() async {
    if (_useLocalOnly && !_legacyAliasAdopted && _authService.currentUser == null) {
      await _localDataSource.adoptLegacyLocalGarments();
      _legacyAliasAdopted = true;
    }
  }

  @override
  Future<List<Garment>> getGarments({
    String? category,
    LaundryStatus? laundryStatus,
    bool? favoritesOnly,
    String? search,
    String? sortBy,
    String? sortOrder,
    int? page,
    int? limit,
  }) async {
    final hasSqlite = await _ensureSqlite();

    if (!_useLocalOnly) {
      try {
        final models = await _apiService.getItems(
          category: category,
          laundryStatus: laundryStatus?.value,
          favoritesOnly: favoritesOnly,
          search: search,
          sortBy: sortBy,
          sortOrder: sortOrder,
          page: page,
          limit: limit,
        );
        final remoteGarments = <Garment>[];
        for (final m in models) {
          final entity = m.toDomain();
          _localCache[entity.id] = entity;
          remoteGarments.add(entity);
        }
        if (hasSqlite && remoteGarments.isNotEmpty) {
          await _localDataSource.upsertGarments(remoteGarments);
        }
        return remoteGarments;
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint(
            '[WardrobeRepo] Remote API unavailable, using local store: $e');
      }
    }

    if (hasSqlite) {
      final localGarments = await _localDataSource.getGarments(
        userId: _currentUserId,
        category: category,
        laundryStatus: laundryStatus,
        favoritesOnly: favoritesOnly,
        search: search,
        sortBy: sortBy,
        sortOrder: sortOrder,
        page: page,
        limit: limit,
      );
      for (final g in localGarments) {
        _localCache[g.id] = g;
      }
      return localGarments;
    }

    // Memory fallback
    var list = _localCache.values.toList();
    if (category != null && category.isNotEmpty) {
      list = list
          .where((g) => g.mainCategory.toLowerCase() == category.toLowerCase())
          .toList();
    }
    if (laundryStatus != null) {
      list = list.where((g) => g.laundryStatus == laundryStatus).toList();
    }
    if (favoritesOnly == true) {
      list = list.where((g) => g.isFavorite).toList();
    }
    if (search != null && search.trim().isNotEmpty) {
      final q = search.trim().toLowerCase();
      list = list
          .where((g) =>
              g.name.toLowerCase().contains(q) ||
              g.id.toLowerCase().contains(q) ||
              g.mainCategory.toLowerCase().contains(q) ||
              (g.subcategory != null &&
                  g.subcategory!.toLowerCase().contains(q)) ||
              g.primaryColor.toLowerCase().contains(q) ||
              (g.brand != null && g.brand!.toLowerCase().contains(q)))
          .toList();
    }
    list.sort((a, b) => a.id.compareTo(b.id));
    return list;
  }

  @override
  Future<Garment?> getGarmentById(String id) async {
    final hasSqlite = await _ensureSqlite();

    if (!_useLocalOnly) {
      try {
        final model = await _apiService.getItemById(id);
        if (model != null) {
          final entity = model.toDomain();
          _localCache[entity.id] = entity;
          if (hasSqlite) {
            await _localDataSource.upsertGarment(entity);
          }
          return entity;
        }
        if (_strictHosted) return null;
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint('[WardrobeRepo] Remote getGarmentById fallback: $e');
      }
    }

    if (hasSqlite) {
      return _localDataSource.getGarmentById(id, userId: _currentUserId);
    }
    return _localCache[id];
  }

  @override
  Future<Garment> saveGarment(Garment garment) async {
    _validateHostedImages(garment);
    final now = DateTime.now();
    final toSave = garment.copyWith(
      userId: _useLocalOnly || garment.userId.isEmpty ? _currentUserId : garment.userId,
      createdAt: garment.createdAt,
      updatedAt: now,
    );

    final hasSqlite = await _ensureSqlite();
    _localCache[toSave.id] = toSave;
    if (_useLocalOnly && !hasSqlite) {
      throw StateError('Persistent garment storage is unavailable.');
    }
    if (hasSqlite) {
      await _localDataSource.upsertGarment(toSave);
    }

    if (!_useLocalOnly) {
      try {
        final model = GarmentModel.fromDomain(toSave);
        final createdModel = await _apiService.createItem(model);
        final entity = createdModel.toDomain();
        _localCache[entity.id] = entity;
        if (hasSqlite) {
          await _localDataSource.upsertGarment(entity);
        }
        return entity;
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint('[WardrobeRepo] Remote save failed: $e');
      }
    }
    return toSave;
  }

  @override
  Future<Garment> updateGarment(Garment garment) async {
    _validateHostedImages(garment);
    final hasSqlite = await _ensureSqlite();
    final previous = hasSqlite
        ? await _localDataSource.getGarmentById(garment.id,
            userId: _currentUserId)
        : _localCache[garment.id];

    final now = DateTime.now();
    if (_useLocalOnly && (!hasSqlite || previous == null)) {
      throw StateError('Cannot update a missing or inaccessible garment.');
    }
    final updated = garment.copyWith(
      userId: _useLocalOnly || garment.userId.isEmpty ? _currentUserId : garment.userId,
      wearCount: _useLocalOnly ? previous!.wearCount : garment.wearCount,
      lastWornDate: _useLocalOnly ? previous!.lastWornDate : garment.lastWornDate,
      updatedAt: now,
    );
    _localCache[updated.id] = updated;
    if (hasSqlite) {
      await _localDataSource.upsertGarment(updated);
      await _cleanupReplacedImages(previous, updated);
    }

    if (!_useLocalOnly) {
      try {
        final model = GarmentModel.fromDomain(updated);
        final resModel = await _apiService.updateItem(updated.id, model);
        final entity = resModel.toDomain();
        _localCache[entity.id] = entity;
        if (hasSqlite) {
          await _localDataSource.upsertGarment(entity);
        }
        return entity;
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint('[WardrobeRepo] Remote update failed: $e');
      }
    }
    return updated;
  }

  @override
  Future<bool> deleteGarment(String id, {bool hardDelete = false}) async {
    final hasSqlite = await _ensureSqlite();
    final existing = hasSqlite
        ? await _localDataSource.getGarmentById(id, userId: _currentUserId)
        : _localCache[id];

    _localCache.remove(id);
    if (hasSqlite) {
      await _localDataSource.deleteGarment(
        id,
        userId: _currentUserId,
        hardDelete: hardDelete,
      );
      if (existing != null) {
        await _cleanupUnreferencedImages(existing, excludeGarmentId: id);
      }
    }

    if (!_useLocalOnly) {
      try {
        return await _apiService.deleteItem(id, hardDelete: hardDelete);
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint('[WardrobeRepo] Remote delete failed: $e');
      }
    }
    return true;
  }

  @override
  Future<Garment> updateLaundryStatus(String id, LaundryStatus status) async {
    if (_useLocalOnly) {
      if (!await _ensureSqlite()) throw StateError('Local database unavailable');
      final updated = await standaloneLaundryRepository!.updateGarmentLaundryStatus(id,status);
      _localCache[id] = updated;
      return updated;
    }
    final existing = await getGarmentById(id);
    if (existing == null) {
      throw Exception('Garment $id not found');
    }

    final updated = existing.copyWith(
      laundryStatus: status,
      updatedAt: DateTime.now(),
    );
    _localCache[id] = updated;
    final hasSqlite = await _ensureSqlite();
    if (hasSqlite) {
      await _localDataSource.upsertGarment(updated);
    }

    if (!_useLocalOnly) {
      try {
        final patched =
            await _apiService.patchItem(id, {'laundry_status': status.value});
        final entity = patched.toDomain();
        _localCache[id] = entity;
        if (hasSqlite) {
          await _localDataSource.upsertGarment(entity);
        }
        return entity;
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint('[WardrobeRepo] Remote patch laundry status failed: $e');
      }
    }
    return updated;
  }

  @override
  Future<Garment> toggleFavorite(String id) async {
    final existing = await getGarmentById(id);
    if (existing == null) {
      throw Exception('Garment $id not found');
    }

    final updated = existing.copyWith(
      isFavorite: !existing.isFavorite,
      updatedAt: DateTime.now(),
    );
    _localCache[id] = updated;
    final hasSqlite = await _ensureSqlite();
    if (hasSqlite) {
      await _localDataSource.upsertGarment(updated);
    }

    if (!_useLocalOnly) {
      try {
        final patched = await _apiService
            .patchItem(id, {'is_favorite': updated.isFavorite});
        final entity = patched.toDomain();
        _localCache[id] = entity;
        if (hasSqlite) {
          await _localDataSource.upsertGarment(entity);
        }
        return entity;
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint('[WardrobeRepo] Remote patch favorite failed: $e');
      }
    }
    return updated;
  }

  @override
  Future<List<WardrobeCategory>> getCategories() async {
    final hasSqlite = await _ensureSqlite();

    if (!_useLocalOnly) {
      try {
        final models = await _apiService.getCategories();
        if (models.isNotEmpty || _strictHosted) {
          final list = models.map((m) => m.toDomain()).toList();
          if (hasSqlite) {
            await _localDataSource.upsertCategories(list,
                userId: _currentUserId);
          }
          return list;
        }
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint('[WardrobeRepo] Remote getCategories failed: $e');
      }
    }

    if (hasSqlite) {
      final local =
          await _localDataSource.getCategories(userId: _currentUserId);
      if (local.isNotEmpty) return local;
    }

    if (_categoryCache.isNotEmpty) {
      return _categoryCache.values.toList();
    }
    return WardrobeCategory.defaultCategories;
  }

  @override
  Future<WardrobeStats> getStats() async {
    final hasSqlite = await _ensureSqlite();

    if (!_useLocalOnly) {
      try {
        final model = await _apiService.getStats();
        return model.toDomain();
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint('[WardrobeRepo] Remote getStats fallback to local: $e');
      }
    }

    if (hasSqlite) {
      return _localDataSource.getStats(userId: _currentUserId);
    }
    return WardrobeStats.fromGarments(_localCache.values.toList());
  }

  @override
  Future<int> importInitialInventory(List<Garment> garments) async {
    for(final garment in garments) {_validateHostedImages(garment);}
    final hasSqlite = await _ensureSqlite();
    if (_useLocalOnly) {
      if (!hasSqlite) throw StateError('Persistent garment storage is unavailable.');
      return _localDataSource.importMissingGarments(
          garments.map((g) => g.copyWith(userId: _currentUserId)).toList());
    }

    if (!_useLocalOnly) {
      try {
        final models = garments.map((g) => GarmentModel.fromDomain(g)).toList();
        final res = await _apiService.importInitial(models);
        final importedCount = (res['imported_count'] as num?)?.toInt() ?? 0;

        for (final g in garments) {
          _localCache[g.id] = g;
        }
        if (hasSqlite) {
          await _localDataSource.upsertGarments(garments);
        }
        return importedCount;
      } catch (e) {
        if (_strictHosted) rethrow;
        debugPrint(
            '[WardrobeRepo] Remote bulk import failed, saving to local: $e');
      }
    }

    int count = 0;
    for (final g in garments) {
      _localCache[g.id] = g;
      count++;
    }
    if (hasSqlite) {
      await _localDataSource.upsertGarments(garments);
    }
    return count;
  }

  Future<void> _cleanupReplacedImages(
    Garment? previous,
    Garment updated,
  ) async {
    if (previous == null) return;
    final oldRefs = {
      previous.originalImageRef,
      previous.processedImageRef,
      previous.thumbnailRef,
    }.whereType<String>().where((r) => r.trim().isNotEmpty);

    final newRefs = {
      updated.originalImageRef,
      updated.processedImageRef,
      updated.thumbnailRef,
    }.whereType<String>().where((r) => r.trim().isNotEmpty).toSet();

    for (final ref in oldRefs) {
      if (newRefs.contains(ref)) continue;
      final refs = await _localDataSource.countImageReferences(
        ref,
        excludeGarmentId: updated.id,
      );
      if (refs == 0) {
        await _imageStorage.deleteManagedImageIfExists(ref);
      }
    }
  }

  Future<void> _cleanupUnreferencedImages(
    Garment garment, {
    required String excludeGarmentId,
  }) async {
    final refs = {
      garment.originalImageRef,
      garment.processedImageRef,
      garment.thumbnailRef,
    }.whereType<String>().where((r) => r.trim().isNotEmpty);

    for (final ref in refs) {
      final count = await _localDataSource.countImageReferences(
        ref,
        excludeGarmentId: excludeGarmentId,
      );
      if (count == 0) {
        await _imageStorage.deleteManagedImageIfExists(ref);
      }
    }
  }
}
