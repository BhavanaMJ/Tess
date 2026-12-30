import 'package:flutter/foundation.dart';

import '../../data/local/orna_local_repository.dart';
import '../../domain/models/orna_category.dart';
import '../../domain/models/orna_dashboard_summary.dart';
import '../../domain/models/orna_item.dart';

/// Central ChangeNotifier state controller for Orna's Night 1 workflows.
class OrnaController extends ChangeNotifier {
  final OrnaLocalRepository repository;

  OrnaController({required this.repository});

  bool _isLoading = false;
  String? _errorMessage;
  OrnaDashboardSummary _summary = OrnaDashboardSummary.empty;
  List<OrnaItem> _items = const [];
  List<OrnaCategory> _categories = const [];
  String? _selectedCategoryId;
  String _searchQuery = '';
  String? metalFilter;
  String? gemstoneFilter;
  bool photosOnly = false;
  List<String> get metals => (_items.map((i) => i.metalDetails?.metalType)
    .whereType<String>().toSet().toList()..sort());
  List<String> get gemstones => (_items.expand((i) => i.gemstoneDetails)
    .map((g) => g.stoneType).toSet().toList()..sort());
  void setStructuredFilters({String? metal, String? gemstone, bool withPhotos = false}) {
    metalFilter = metal;
    gemstoneFilter = gemstone;
    photosOnly = withPhotos;
    notifyListeners();
  }

  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;
  OrnaDashboardSummary get summary => _summary;
  List<OrnaItem> get items => _items.where((item) => item.matchesSearch(_searchQuery) &&
      (metalFilter == null || item.metalDetails?.metalType == metalFilter) &&
      (gemstoneFilter == null || item.gemstoneDetails.any((g) => g.stoneType == gemstoneFilter)) &&
      (!photosOnly || item.photos.isNotEmpty)).toList();
  String get searchQuery => _searchQuery;

  void setSearchQuery(String query) {
    _searchQuery = query;
    notifyListeners();
  }
  List<OrnaCategory> get categories => _categories;
  String? get selectedCategoryId => _selectedCategoryId;

  /// Loads categories, items, and dashboard summary from local SQLite.
  Future<void> loadAll() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      await repository.seedDefaultCategories();
      _categories = await repository.listCategories();
      _items = await repository.listItems(categoryId: _selectedCategoryId);
      _summary = await repository.getDashboardSummary();
    } catch (e) {
      _errorMessage = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> selectCategoryFilter(String? categoryId) async {
    _selectedCategoryId = categoryId;
    metalFilter = null;
    gemstoneFilter = null;
    photosOnly = false;
    try {
      _items = await repository.listItems(categoryId: _selectedCategoryId);
      _errorMessage = null;
    } catch (e) {
      _errorMessage = e.toString();
    }
    notifyListeners();
  }

  Future<void> recordWear(List<String> itemIds) => repository.recordWear(itemIds);

  Future<List<Map<String, Object?>>> listWearHistory({String? itemId}) =>
      repository.listWearHistory(itemId: itemId);

  Future<void> updateWearDate(String eventId, DateTime date) => repository.updateWearDate(eventId,date);
  Future<void> undoWear(String eventId) => repository.undoWear(eventId);

  Future<OrnaItem?> loadItem(String itemId) async {
    return repository.getItemById(itemId);
  }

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
    final item = await repository.createItem(
      name: name,
      categoryId: categoryId,
      notes: notes,
      purchaseDate: purchaseDate,
      purchasePrice: purchasePrice,
      estimatedValue: estimatedValue,
      photoSourcePaths: photoSourcePaths,
      metalDetails: metalDetails,
      gemstoneDetails: gemstoneDetails,
    );
    await loadAll();
    return item;
  }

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
    final item = await repository.updateItem(
      itemId: itemId,
      name: name,
      categoryId: categoryId,
      notes: notes,
      purchaseDate: purchaseDate,
      purchasePrice: purchasePrice,
      estimatedValue: estimatedValue,
      newPhotoSourcePaths: newPhotoSourcePaths,
      removePhotoIds: removePhotoIds,
      clearMetalDetails: clearMetalDetails,
      metalDetails: metalDetails,
      replaceGemstones: replaceGemstones,
      gemstoneDetails: gemstoneDetails,
    );
    await loadAll();
    return item;
  }

  Future<void> deleteItem(String itemId) async {
    await repository.deleteItem(itemId);
    await loadAll();
  }

  Future<OrnaCategory> createCategory(String name) async {
    final cat = await repository.createCategory(name);
    await loadAll();
    return cat;
  }

  Future<OrnaCategory> updateCategory(String categoryId, String newName) async {
    final cat = await repository.updateCategory(categoryId, newName);
    await loadAll();
    return cat;
  }

  Future<void> deleteCategory(String categoryId) async {
    if (_selectedCategoryId == categoryId) {
      _selectedCategoryId = null;
    }
    await repository.deleteCategory(categoryId);
    await loadAll();
  }
}

