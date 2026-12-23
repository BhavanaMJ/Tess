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
  PiggyLocalJarsRepository? get localJarsRepository =>
      _localRepository == null ? null : PiggyLocalJarsRepository(_localRepository!.dataSource);
  PiggyLocalBudgetRepository? get localBudgetRepository =>
      _localRepository == null ? null : PiggyLocalBudgetRepository(_localRepository!.dataSource);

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
        await localRepo.createTransaction(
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

  Future<void> markBillPaid(String billId) async {
    if (_isSubmitting) return;
    _isSubmitting = true;
    notifyListeners();
    try {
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
        final jar = await localJars.createJar(
          name: name,
          targetAmount: targetAmount,
          targetDate: targetDate,
        );
        final initialSaved = double.tryParse(savedAmount.trim()) ?? 0;
        if (initialSaved > 0) {
          await localJars.contributeToJar(jar.id, amount: savedAmount.trim());
        }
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
      await _apiService.updateSavingsJar(
        jarId,
        name: name,
        targetAmount: targetAmount,
        savedAmount: savedAmount,
        addAmount: addAmount,
        status: status,
      );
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
      await _apiService.deleteSavingsJar(jarId);
      await loadDashboard(refresh: true);
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }
}

