import 'package:flutter/foundation.dart';
import '../../../data/local/piggy_local_budget_repository.dart';
import '../../../data/local/piggy_local_jars_repository.dart';
import '../../../data/local/piggy_local_ledger_repository.dart';
import '../models/dashboard_models.dart';
import '../services/piggy_api_service.dart';

class PiggyDashboardController extends ChangeNotifier {
  final PiggyApiService _apiService;
  final PiggyLocalLedgerRepository? _localRepository;

  PiggyDashboardController({
    PiggyApiService? apiService,
    PiggyLocalLedgerRepository? localRepository,
  })  : _apiService = apiService ?? PiggyApiService(),
        _localRepository = localRepository;

  bool get isLocalMode => _localRepository != null;
  PiggyLocalLedgerRepository? get localRepository => _localRepository;
  PiggyLocalJarsRepository? get localJarsRepository => _localRepository == null
      ? null
      : PiggyLocalJarsRepository(_localRepository!.dataSource);
  PiggyLocalBudgetRepository? get localBudgetRepository =>
      _localRepository == null
          ? null
          : PiggyLocalBudgetRepository(_localRepository!.dataSource);

  PiggyDashboardData? _data;
  ReportingPeriod _selectedPeriod = ReportingPeriod.thisMonth;
  bool _isLoading = false;
  bool _isRefreshing = false;
  bool _isSubmitting = false;
  bool _hideBalance = false;
  String? _errorMessage;

  PiggyDashboardData? get data => _data;
  ReportingPeriod get selectedPeriod => _selectedPeriod;
  bool get isLoading => _isLoading;
  bool get isRefreshing => _isRefreshing;
  bool get isSubmitting => _isSubmitting;
  bool get hideBalance => _hideBalance;
  String? get errorMessage => _errorMessage;

  void toggleHideBalance() {
    _hideBalance = !_hideBalance;
    notifyListeners();
  }

  Future<void> loadDashboard({bool refresh = false}) async {
    if (refresh) {
      _isRefreshing = true;
    } else {
      _isLoading = true;
    }
    _errorMessage = null;
    notifyListeners();

    try {
      final localRepo = _localRepository;
      if (localRepo != null) {
        _data = await localRepo.fetchDashboardData(period: _selectedPeriod);
      } else {
        _data = await _apiService.fetchDashboard(period: _selectedPeriod);
      }
    } catch (e) {
      _errorMessage = e.toString().replaceFirst('ApiException', '').trim();
      if (_errorMessage?.isEmpty ?? true) {
        _errorMessage = 'Unable to connect to Piggy backend.';
      }
    } finally {
      _isLoading = false;
      _isRefreshing = false;
      notifyListeners();
    }
  }

  Future<void> changePeriod(ReportingPeriod period) async {
    if (_selectedPeriod == period) return;
    _selectedPeriod = period;
    await loadDashboard(refresh: true);
  }

  Future<bool> addTransaction({
    required String title,
    required String amount,
    required String transactionType,
    required String category,
    required String transactionDate,
    String? categoryId,
    String? subcategoryId,
    String? subcategory,
    String? transactionTime,
    String? paymentMethod,
    String? notes,
    Uint8List? attachmentBytes,
    String? attachmentFilename,
  }) async {
    if (_isSubmitting) return false;
    _isSubmitting = true;
    notifyListeners();
    try {
      final localRepo = _localRepository;
      if (localRepo != null) {
        final created = await localRepo.createTransaction(
          title: title,
          amount: amount,
          transactionType: transactionType,
          category: category,
          categoryId: categoryId,
          subcategoryId: subcategoryId,
          subcategory: subcategory,
          transactionDate: transactionDate,
          transactionTime: transactionTime,
          paymentMethod: paymentMethod,
          notes: notes,
        );
        if (attachmentBytes != null && attachmentFilename != null) {
          await localRepo.saveTransactionAttachment(
            transactionId: created.id,
            filename: attachmentFilename,
            bytes: attachmentBytes,
          );
        }
        await loadDashboard(refresh: true);
        return true;
      }
      final created = await _apiService.createTransaction(
        title: title,
        amount: amount,
        transactionType: transactionType,
        category: category,
        categoryId: categoryId,
        subcategoryId: subcategoryId,
        subcategory: subcategory,
        transactionDate: transactionDate,
        transactionTime: transactionTime,
        paymentMethod: paymentMethod,
        notes: notes,
      );
      if (attachmentBytes != null && attachmentFilename != null) {
        await _apiService.uploadAttachmentBytes(
          created.id,
          filename: attachmentFilename,
          bytes: attachmentBytes,
        );
      }
      await loadDashboard(refresh: true);
      return true;
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }

  Future<bool> editTransaction(
    String id, {
    String? title,
    String? amount,
    String? transactionType,
    String? category,
    String? categoryId,
    String? subcategoryId,
    String? subcategory,
    String? paymentMethod,
    String? transactionDate,
    String? transactionTime,
    String? notes,
    Uint8List? attachmentBytes,
    String? attachmentFilename,
  }) async {
    if (_isSubmitting) return false;
    _isSubmitting = true;
    notifyListeners();
    try {
      final localRepo = _localRepository;
      if (localRepo != null) {
        await localRepo.updateTransaction(
          id,
          title: title,
          amount: amount,
          transactionType: transactionType,
          category: category,
          categoryId: categoryId,
          subcategoryId: subcategoryId,
          subcategory: subcategory,
          paymentMethod: paymentMethod,
          transactionDate: transactionDate,
          transactionTime: transactionTime,
          notes: notes,
        );
        if (attachmentBytes != null && attachmentFilename != null) {
          await localRepo.saveTransactionAttachment(
            transactionId: id,
            filename: attachmentFilename,
            bytes: attachmentBytes,
          );
        }
        await loadDashboard(refresh: true);
        return true;
      }
      await _apiService.updateTransaction(
        id,
        title: title,
        amount: amount,
        transactionType: transactionType,
        category: category,
        categoryId: categoryId,
        subcategoryId: subcategoryId,
        subcategory: subcategory,
        paymentMethod: paymentMethod,
        transactionDate: transactionDate,
        transactionTime: transactionTime,
        notes: notes,
      );
      if (attachmentBytes != null && attachmentFilename != null) {
        await _apiService.uploadAttachmentBytes(
          id,
          filename: attachmentFilename,
          bytes: attachmentBytes,
        );
      }
      await loadDashboard(refresh: true);
      return true;
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }

  Future<void> deleteTransaction(String id) async {
    if (_isSubmitting) return;
    _isSubmitting = true;
    notifyListeners();
    try {
      final localRepo = _localRepository;
      if (localRepo != null) {
        await localRepo.deleteTransaction(id);
      } else {
        await _apiService.deleteTransaction(id);
      }
      await loadDashboard(refresh: true);
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }

  Future<List<CategoryModel>> listCategories({String? transactionType}) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      return localRepo.listCategories(categoryType: transactionType);
    }
    return _apiService.listCategories(transactionType: transactionType);
  }

  Future<CategoryModel> createCategory({
    required String name,
    required String transactionType,
  }) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      return localRepo.createCategory(
        name: name,
        categoryType: transactionType,
      );
    }
    return _apiService.createCategory(
      name: name,
      transactionType: transactionType,
    );
  }

  Future<CategoryModel?> updateCategory(
    String categoryId, {
    required String name,
  }) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      return localRepo.updateCategory(categoryId, name: name);
    }
    return null;
  }

  Future<void> deleteCategory(String categoryId) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      await localRepo.deleteCategory(categoryId);
      await loadDashboard(refresh: true);
      return;
    }
    await _apiService.deleteCategory(categoryId);
  }

  Future<SubcategoryModel?> createSubcategory({
    required String categoryId,
    required String name,
  }) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      return localRepo.createSubcategory(categoryId: categoryId, name: name);
    }
    return null;
  }

  Future<SubcategoryModel?> updateSubcategory(
    String subcategoryId, {
    required String name,
  }) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      return localRepo.updateSubcategory(subcategoryId, name: name);
    }
    return null;
  }

  Future<void> deleteSubcategory(String subcategoryId) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      await localRepo.deleteSubcategory(subcategoryId);
    }
  }

  Future<List<AttachmentModel>> listAttachments(String txId) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      return localRepo.listTransactionAttachments(txId);
    }
    return _apiService.listAttachments(txId);
  }

  Future<Uint8List> getAttachmentBytes(String attId) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      return localRepo.readAttachmentBytes(attId);
    }
    return _apiService.getAttachmentBytes(attId);
  }

  Future<void> deleteAttachment(String attId) async {
    final localRepo = _localRepository;
    if (localRepo != null) {
      await localRepo.deleteAttachment(attId);
      await loadDashboard(refresh: true);
      return;
    }
    await _apiService.deleteAttachment(attId);
  }

  Future<void> markBillPaid(String billId) async {
    if (_isSubmitting) return;
    _isSubmitting = true;
    notifyListeners();
    try {
      if (_localRepository != null) {
        throw UnsupportedError(
            'Bill payments are not available in offline mode.');
      }
      await _apiService.updateBillStatus(billId, 'PAID');
      await loadDashboard(refresh: true);
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }

  Future<void> createSavingsJar({
    required String name,
    required String targetAmount,
    String savedAmount = '0.00',
    String? targetDate,
  }) async {
    if (_isSubmitting) return;
    _isSubmitting = true;
    notifyListeners();
    try {
      final localJars = localJarsRepository;
      if (localJars != null) {
        await localJars.createJar(
          name: name,
          targetAmount: targetAmount,
          targetDate: targetDate,
          initialSavedAmount: savedAmount,
        );
      } else {
        await _apiService.createSavingsJar(
          name: name,
          targetAmount: targetAmount,
          savedAmount: savedAmount,
          targetDate: targetDate,
        );
      }
      await loadDashboard(refresh: true);
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }

  Future<void> saveBudget({
    required String periodMonth,
    required String budgetAmount,
    String category = 'OVERALL',
  }) async {
    if (_isSubmitting) return;
    _isSubmitting = true;
    notifyListeners();
    try {
      await _apiService.upsertBudget(
        periodMonth: periodMonth,
        category: category,
        budgetAmount: budgetAmount,
      );
      await loadDashboard(refresh: true);
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }

  Future<void> updateSavingsJar(
    String jarId, {
    String? name,
    String? targetAmount,
    String? savedAmount,
    String? addAmount,
    String? status,
  }) async {
    if (_isSubmitting) return;
    _isSubmitting = true;
    notifyListeners();
    try {
      final local = localJarsRepository;
      if (local != null) {
        final existing = await local.getJar(jarId);
        if (existing == null) throw StateError('Savings jar not found.');
        if (savedAmount != null && savedAmount != existing.savedAmount) {
          throw ArgumentError('Use contributions or withdrawals to change the saved amount.');
        }
        if (addAmount != null) {
          throw ArgumentError('Use the contribution action to add savings.');
        }
        await local.updateJar(jarId, name: name, targetAmount: targetAmount, status: status);
      } else {
        await _apiService.updateSavingsJar(
          jarId,
          name: name,
          targetAmount: targetAmount,
          savedAmount: savedAmount,
          addAmount: addAmount,
          status: status,
        );
      }
      await loadDashboard(refresh: true);
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }

  Future<void> deleteSavingsJar(String jarId) async {
    if (_isSubmitting) return;
    _isSubmitting = true;
    notifyListeners();
    try {
      final local = localJarsRepository;
      if (local != null) {
        await local.deleteJar(jarId);
      } else {
        await _apiService.deleteSavingsJar(jarId);
      }
      await loadDashboard(refresh: true);
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }
}
