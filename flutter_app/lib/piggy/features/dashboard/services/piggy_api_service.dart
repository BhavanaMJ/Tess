import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;
import '../../../../core/auth/auth_service.dart';
import '../../../../core/network/api_client.dart';
import '../models/dashboard_models.dart';

/// Backend API service for Piggy Financial Dashboard.
/// Communicates exclusively with `/api/v1/piggy/*` using TESS's reusable ApiClient.
class PiggyApiService {
  final ApiClient _apiClient;
  final String _prefix;

  PiggyApiService({
    ApiClient? apiClient,
    String prefix = '/api/v1/piggy',
  })  : _apiClient = apiClient ?? ApiClient(),
        _prefix = prefix;

  Future<PiggyDashboardData> fetchDashboard({
    ReportingPeriod period = ReportingPeriod.thisMonth,
  }) async {
    final resp = await _apiClient.get(
      '$_prefix/dashboard',
      queryParams: {'period': period.apiValue},
    );
    return PiggyDashboardData.fromJson(resp as Map<String, dynamic>);
  }

  Future<List<TransactionModel>> listTransactions({
    String? q,
    String? transactionType,
    String? category,
    String? categoryId,
    String? subcategory,
    String? paymentMethod,
    String? startDate,
    String? endDate,
    String sortBy = 'newest',
    int limit = 50,
    int offset = 0,
  }) async {
    final params = <String, String>{
      'limit': limit.toString(),
      'offset': offset.toString(),
      'sort_by': sortBy,
    };
    if (q != null && q.trim().isNotEmpty) params['q'] = q.trim();
    if (transactionType != null && transactionType.isNotEmpty) {
      params['transaction_type'] = transactionType;
    }
    if (category != null && category.isNotEmpty) params['category'] = category;
    if (categoryId != null && categoryId.isNotEmpty) params['category_id'] = categoryId;
    if (subcategory != null && subcategory.isNotEmpty) params['subcategory'] = subcategory;
    if (paymentMethod != null && paymentMethod.isNotEmpty) {
      params['payment_method'] = paymentMethod;
    }
    if (startDate != null && startDate.isNotEmpty) params['start_date'] = startDate;
    if (endDate != null && endDate.isNotEmpty) params['end_date'] = endDate;

    final resp = await _apiClient.get('$_prefix/transactions', queryParams: params);
    final list = resp as List<dynamic>;
    return list
        .map((e) => TransactionModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<String> exportTransactionsCsv({
    String? q,
    String? transactionType,
    String? category,
    String? paymentMethod,
    String? startDate,
    String? endDate,
    String sortBy = 'newest',
  }) async {
    final params = <String, String>{'sort_by': sortBy};
    if (q != null && q.trim().isNotEmpty) params['q'] = q.trim();
    if (transactionType != null && transactionType.isNotEmpty) {
      params['transaction_type'] = transactionType;
    }
    if (category != null && category.isNotEmpty) params['category'] = category;
    if (paymentMethod != null && paymentMethod.isNotEmpty) {
      params['payment_method'] = paymentMethod;
    }
    if (startDate != null && startDate.isNotEmpty) params['start_date'] = startDate;
    if (endDate != null && endDate.isNotEmpty) params['end_date'] = endDate;

    final uri = Uri.parse('${_apiClient.config.apiBaseUrl}$_prefix/transactions/export')
        .replace(queryParameters: params);
    final token = await AuthService().getAccessToken();
    final headers = <String, String>{
      if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
    };
    final resp = await http.get(uri, headers: headers);
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return utf8.decode(resp.bodyBytes);
    }
    throw ApiException(statusCode: resp.statusCode, message: 'CSV export failed');
  }

  Future<TransactionModel> createTransaction({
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
  }) async {
    final resp = await _apiClient.post(
      '$_prefix/transactions',
      body: {
        'title': title,
        'amount': amount,
        'currency': 'INR',
        'decimal_places': 2,
        'transaction_type': transactionType,
        'category': category,
        if (categoryId != null) 'category_id': categoryId,
        if (subcategoryId != null) 'subcategory_id': subcategoryId,
        if (subcategory != null) 'subcategory': subcategory,
        'transaction_date': transactionDate,
        if (transactionTime != null) 'transaction_time': transactionTime,
        'payment_method': paymentMethod,
        'notes': notes,
      },
    );
    return TransactionModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<TransactionModel> updateTransaction(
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
  }) async {
    final body = <String, dynamic>{};
    if (title != null) body['title'] = title;
    if (amount != null) body['amount'] = amount;
    if (transactionType != null) body['transaction_type'] = transactionType;
    if (category != null) body['category'] = category;
    if (categoryId != null) body['category_id'] = categoryId;
    if (subcategoryId != null) body['subcategory_id'] = subcategoryId;
    if (subcategory != null) body['subcategory'] = subcategory;
    if (paymentMethod != null) body['payment_method'] = paymentMethod;
    if (transactionDate != null) body['transaction_date'] = transactionDate;
    if (transactionTime != null) body['transaction_time'] = transactionTime;
    if (notes != null) body['notes'] = notes;

    final resp = await _apiClient.patch('$_prefix/transactions/$id', body: body);
    return TransactionModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<void> deleteTransaction(String id) async {
    await _apiClient.delete('$_prefix/transactions/$id');
  }

  Future<List<SavingsJarModel>> listSavingsJars() async {
    final resp = await _apiClient.get('$_prefix/savings-jars');
    final list = resp as List<dynamic>;
    return list
        .map((e) => SavingsJarModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<SavingsJarModel> createSavingsJar({
    required String name,
    String? description,
    required String targetAmount,
    String savedAmount = '0.00',
    String? targetDate,
    String? colorHex,
    String jarStyle = 'classic',
  }) async {
    final resp = await _apiClient.post(
      '$_prefix/savings-jars',
      body: {
        'name': name,
        if (description != null) 'description': description,
        'target_amount': targetAmount,
        'saved_amount': savedAmount,
        'currency': 'INR',
        'decimal_places': 2,
        'target_date': targetDate,
        if (colorHex != null) 'color_hex': colorHex,
        'jar_style': jarStyle,
      },
    );
    return SavingsJarModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<SavingsJarModel> contributeToJar(
    String jarId, {
    required String amount,
    String? note,
    String? idempotencyKey,
  }) async {
    final resp = await _apiClient.post(
      '$_prefix/savings-jars/$jarId/contributions',
      body: {
        'amount': amount,
        if (note != null) 'note': note,
        if (idempotencyKey != null) 'idempotency_key': idempotencyKey,
      },
    );
    return SavingsJarModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<SavingsJarModel> withdrawFromJar(
    String jarId, {
    required String amount,
    String? note,
    String? idempotencyKey,
  }) async {
    final resp = await _apiClient.post(
      '$_prefix/savings-jars/$jarId/withdrawals',
      body: {
        'amount': amount,
        if (note != null) 'note': note,
        if (idempotencyKey != null) 'idempotency_key': idempotencyKey,
      },
    );
    return SavingsJarModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<SavingsJarModel> pauseJar(String jarId) async {
    final resp = await _apiClient.post('$_prefix/savings-jars/$jarId/pause');
    return SavingsJarModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<SavingsJarModel> resumeJar(String jarId) async {
    final resp = await _apiClient.post('$_prefix/savings-jars/$jarId/resume');
    return SavingsJarModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<SavingsJarModel> archiveJar(String jarId) async {
    final resp = await _apiClient.post('$_prefix/savings-jars/$jarId/archive');
    return SavingsJarModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<List<JarActivityModel>> listJarActivities(String jarId) async {
    final resp = await _apiClient.get('$_prefix/savings-jars/$jarId/activities');
    final list = resp as List<dynamic>;
    return list
        .map((e) => JarActivityModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<JarProgressModel> getJarProgress(String jarId) async {
    final resp = await _apiClient.get('$_prefix/savings-jars/$jarId/progress');
    return JarProgressModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<SavingsJarModel> confirmJarPurchase(
    String jarId, {
    required String purchaseAmount,
    required String purchaseDate,
    required String description,
    String category = 'Shopping',
    bool completeJar = true,
    String? idempotencyKey,
  }) async {
    final resp = await _apiClient.post(
      '$_prefix/savings-jars/$jarId/purchase-confirmation',
      body: {
        'purchase_amount': purchaseAmount,
        'purchase_date': purchaseDate,
        'description': description,
        'category': category,
        'complete_jar': completeJar,
        if (idempotencyKey != null) 'idempotency_key': idempotencyKey,
      },
    );
    final map = resp as Map<String, dynamic>;
    return SavingsJarModel.fromJson(map['jar'] as Map<String, dynamic>);
  }

  Future<SavingsJarModel> reverseJarActivity(String jarId, String activityId) async {
    final resp = await _apiClient.post(
      '$_prefix/savings-jars/$jarId/activities/$activityId/reverse',
    );
    return SavingsJarModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<SavingsJarModel> updateSavingsJar(
    String jarId, {
    String? name,
    String? targetAmount,
    String? savedAmount,
    String? addAmount,
    String? status,
  }) async {
    final body = <String, dynamic>{};
    if (name != null) body['name'] = name;
    if (targetAmount != null) body['target_amount'] = targetAmount;
    if (savedAmount != null) body['saved_amount'] = savedAmount;
    if (addAmount != null) body['add_amount'] = addAmount;
    if (status != null) body['status'] = status;

    final resp = await _apiClient.patch('$_prefix/savings-jars/$jarId', body: body);
    return SavingsJarModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<void> deleteSavingsJar(String jarId) async {
    await _apiClient.delete('$_prefix/savings-jars/$jarId');
  }

  Future<void> upsertBudget({
    required String periodMonth,
    String category = 'OVERALL',
    required String budgetAmount,
  }) async {
    await _apiClient.post(
      '$_prefix/budgets',
      body: {
        'period_month': periodMonth,
        'category': category,
        'budget_amount': budgetAmount,
        'currency': 'INR',
        'decimal_places': 2,
      },
    );
  }

  Future<BillModel> updateBillStatus(String billId, String status) async {
    final resp = await _apiClient.patch(
      '$_prefix/bills/$billId',
      body: {'status': status},
    );
    return BillModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<List<Map<String, dynamic>>> listNotifications() async {
    final resp = await _apiClient.get('$_prefix/notifications');
    final map = resp as Map<String, dynamic>;
    final list = map['notifications'] as List<dynamic>? ?? [];
    return list.cast<Map<String, dynamic>>();
  }

  // ── Categories & Attachments ─────────────────────────────────────────────

  Future<List<CategoryModel>> listCategories({String? transactionType}) async {
    final params = <String, String>{};
    if (transactionType != null && transactionType.isNotEmpty) {
      params['transaction_type'] = transactionType;
    }
    final resp = await _apiClient.get('$_prefix/categories', queryParams: params);
    final list = resp as List<dynamic>;
    return list
        .map((e) => CategoryModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<CategoryModel> createCategory({
    required String name,
    required String transactionType,
    String iconName = 'category',
    String colorHex = '#F4A6B7',
  }) async {
    final resp = await _apiClient.post(
      '$_prefix/categories',
      body: {
        'name': name,
        'transaction_type': transactionType,
        'icon_name': iconName,
        'color_hex': colorHex,
      },
    );
    return CategoryModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<void> deleteCategory(String categoryId) async {
    await _apiClient.delete('$_prefix/categories/$categoryId');
  }

  Future<List<AttachmentModel>> listAttachments(String txId) async {
    final resp = await _apiClient.get('$_prefix/transactions/$txId/attachments');
    final list = resp as List<dynamic>;
    return list
        .map((e) => AttachmentModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<AttachmentModel> uploadAttachmentBytes(
    String txId, {
    required String filename,
    required Uint8List bytes,
  }) async {
    final uri = Uri.parse(
      '${_apiClient.config.apiBaseUrl}$_prefix/transactions/$txId/attachments',
    );
    final req = http.MultipartRequest('POST', uri);
    final token = await AuthService().getAccessToken();
    if (token != null && token.isNotEmpty) {
      req.headers['Authorization'] = 'Bearer $token';
    }
    req.files.add(http.MultipartFile.fromBytes('file', bytes, filename: filename));
    final streamed = await req.send();
    final body = await streamed.stream.bytesToString();
    if (streamed.statusCode >= 200 && streamed.statusCode < 300) {
      return AttachmentModel.fromJson(jsonDecode(body) as Map<String, dynamic>);
    }
    throw ApiException(statusCode: streamed.statusCode, message: 'Attachment upload failed');
  }

  Future<void> deleteAttachment(String attId) async {
    await _apiClient.delete('$_prefix/attachments/$attId');
  }

  Future<Uint8List> getAttachmentBytes(String attId) async {
    final uri = Uri.parse(
      '${_apiClient.config.apiBaseUrl}$_prefix/attachments/$attId/content',
    );
    final token = await AuthService().getAccessToken();
    final headers = <String, String>{
      if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
    };
    final resp = await http.get(uri, headers: headers);
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return resp.bodyBytes;
    }
    throw ApiException(statusCode: resp.statusCode, message: 'Could not load attachment');
  }

  // ── Feature 04: Budget Planner ───────────────────────────────────────────

  Future<List<BudgetPlanModel>> listBudgetPlans() async {
    final resp = await _apiClient.get('$_prefix/budget-plans');
    final list = resp as List<dynamic>;
    return list
        .map((e) => BudgetPlanModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<BudgetPlanModel> createBudgetPlan({
    required String name,
    String budgetType = 'COMBINED',
    String periodType = 'MONTHLY',
    required String startDate,
    required String endDate,
    required String overallLimit,
    String rolloverPolicy = 'NONE',
    List<Map<String, dynamic>> categoryLimits = const [],
  }) async {
    final resp = await _apiClient.post(
      '$_prefix/budget-plans',
      body: {
        'name': name,
        'budget_type': budgetType,
        'period_type': periodType,
        'start_date': startDate,
        'end_date': endDate,
        'overall_limit': overallLimit,
        'rollover_policy': rolloverPolicy,
        'category_limits': categoryLimits,
      },
    );
    return BudgetPlanModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<BudgetPlanModel> pauseBudgetPlan(String id) async {
    final resp = await _apiClient.post('$_prefix/budget-plans/$id/pause');
    return BudgetPlanModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<BudgetPlanModel> resumeBudgetPlan(String id) async {
    final resp = await _apiClient.post('$_prefix/budget-plans/$id/resume');
    return BudgetPlanModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<BudgetPlanModel> archiveBudgetPlan(String id) async {
    final resp = await _apiClient.post('$_prefix/budget-plans/$id/archive');
    return BudgetPlanModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<List<BudgetHistoryModel>> listBudgetHistory(String id) async {
    final resp = await _apiClient.get('$_prefix/budget-plans/$id/history');
    final list = resp as List<dynamic>;
    return list
        .map((e) => BudgetHistoryModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  // ── Feature 05: Financial Calendar ───────────────────────────────────────

  Future<List<CalendarEventModel>> listCalendarEvents({
    required String startDate,
    required String endDate,
    List<String>? eventTypes,
  }) async {
    final params = <String, String>{
      'start_date': startDate,
      'end_date': endDate,
    };
    if (eventTypes != null && eventTypes.isNotEmpty) {
      params['event_types'] = eventTypes.join(',');
    }
    final resp = await _apiClient.get('$_prefix/calendar/events', queryParams: params);
    final list = resp as List<dynamic>;
    return list
        .map((e) => CalendarEventModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<CalendarDaySummaryModel> getCalendarDaySummary(String targetDate) async {
    final resp = await _apiClient.get(
      '$_prefix/calendar/day-summary',
      queryParams: {'target_date': targetDate},
    );
    return CalendarDaySummaryModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<void> createReminder({
    required String title,
    String? description,
    required String reminderDate,
    String? reminderTime,
  }) async {
    await _apiClient.post(
      '$_prefix/calendar/reminders',
      body: {
        'title': title,
        if (description != null) 'description': description,
        'reminder_date': reminderDate,
        if (reminderTime != null) 'reminder_time': reminderTime,
      },
    );
  }

  Future<void> completeReminder(String id) async {
    await _apiClient.post('$_prefix/calendar/reminders/$id/complete');
  }

  Future<void> deleteReminder(String id) async {
    await _apiClient.delete('$_prefix/calendar/reminders/$id');
  }

  // ── Feature 06: Financial Analytics ──────────────────────────────────────

  Future<AnalyticsOverviewModel> getAnalyticsOverview({
    String period = 'this_month',
    String? startDate,
    String? endDate,
  }) async {
    final params = <String, String>{'period': period};
    if (startDate != null) params['start_date'] = startDate;
    if (endDate != null) params['end_date'] = endDate;
    final resp = await _apiClient.get('$_prefix/analytics/overview', queryParams: params);
    return AnalyticsOverviewModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<String> exportAnalyticsCsv({
    String period = 'this_month',
    String? startDate,
    String? endDate,
  }) async {
    final params = <String, String>{'period': period};
    if (startDate != null) params['start_date'] = startDate;
    if (endDate != null) params['end_date'] = endDate;
    final uri = Uri.parse('${_apiClient.config.apiBaseUrl}$_prefix/analytics/export')
        .replace(queryParameters: params);
    final token = await AuthService().getAccessToken();
    final headers = <String, String>{
      if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
    };
    final resp = await http.get(uri, headers: headers);
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return utf8.decode(resp.bodyBytes);
    }
    throw ApiException(statusCode: resp.statusCode, message: 'Analytics export failed');
  }

  // ── Feature 07: Recurring Transactions ───────────────────────────────────

  Future<List<RecurringScheduleModel>> listRecurringSchedules() async {
    final resp = await _apiClient.get('$_prefix/recurring/schedules');
    final list = resp as List<dynamic>;
    return list
        .map((e) => RecurringScheduleModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<RecurringScheduleModel> createRecurringSchedule({
    required String title,
    required String transactionType,
    required String amount,
    required String category,
    String? paymentMethod,
    required String frequency,
    required String startDate,
    String postingMode = 'REQUIRE_CONFIRMATION',
  }) async {
    final resp = await _apiClient.post(
      '$_prefix/recurring/schedules',
      body: {
        'title': title,
        'transaction_type': transactionType,
        'amount': amount,
        'category': category,
        if (paymentMethod != null) 'payment_method': paymentMethod,
        'frequency': frequency,
        'start_date': startDate,
        'posting_mode': postingMode,
      },
    );
    return RecurringScheduleModel.fromJson(resp as Map<String, dynamic>);
  }

  Future<void> pauseRecurringSchedule(String id) async {
    await _apiClient.post('$_prefix/recurring/schedules/$id/pause');
  }

  Future<void> resumeRecurringSchedule(String id) async {
    await _apiClient.post('$_prefix/recurring/schedules/$id/resume');
  }

  Future<void> cancelRecurringSchedule(String id) async {
    await _apiClient.post('$_prefix/recurring/schedules/$id/cancel');
  }

  Future<List<RecurringOccurrenceModel>> listRecurringOccurrences({String? status}) async {
    final params = <String, String>{};
    if (status != null) params['status'] = status;
    final resp = await _apiClient.get('$_prefix/recurring/occurrences', queryParams: params);
    final list = resp as List<dynamic>;
    return list
        .map((e) => RecurringOccurrenceModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<void> processDueOccurrences() async {
    await _apiClient.post('$_prefix/recurring/process-due');
  }

  Future<void> approveOccurrence(String occId) async {
    await _apiClient.post('$_prefix/recurring/occurrences/$occId/approve');
  }

  Future<void> skipOccurrence(String occId) async {
    await _apiClient.post('$_prefix/recurring/occurrences/$occId/skip');
  }

  // ---------------------------------------------------------------------------
  // Feature 08: Financial Intelligence
  // ---------------------------------------------------------------------------

  Future<IntelligenceOverviewModel> getIntelligenceOverview() async {
    final res = await _apiClient.get('$_prefix/intelligence/overview');
    return IntelligenceOverviewModel.fromJson(res as Map<String, dynamic>);
  }

  Future<IntelligenceOverviewModel> refreshIntelligenceInsights() async {
    final res = await _apiClient.post('$_prefix/intelligence/insights/refresh');
    return IntelligenceOverviewModel.fromJson(res as Map<String, dynamic>);
  }

  Future<void> dismissIntelligenceInsight(String insightId) async {
    await _apiClient.post('$_prefix/intelligence/insights/$insightId/dismiss');
  }

  Future<void> markIntelligenceInsightRead(String insightId) async {
    await _apiClient.post('$_prefix/intelligence/insights/$insightId/read');
  }

  Future<AIExplanationModel> explainIntelligenceInsight(String insightId) async {
    final res = await _apiClient.post('$_prefix/intelligence/insights/$insightId/explain');
    return AIExplanationModel.fromJson(res as Map<String, dynamic>);
  }

  // ---------------------------------------------------------------------------
  // Feature 09: Wishlist & Purchase Planner
  // ---------------------------------------------------------------------------

  Future<List<WishlistItemModel>> listWishlistItems({
    String? search,
    String? priority,
    String? status,
  }) async {
    final qp = <String, String>{};
    if (search != null && search.isNotEmpty) qp['search'] = search;
    if (priority != null && priority.isNotEmpty) qp['priority'] = priority;
    if (status != null && status.isNotEmpty) qp['status'] = status;
    final query = qp.isEmpty ? '' : '?${Uri(queryParameters: qp).query}';
    final res = await _apiClient.get('$_prefix/wishlist$query');
    return (res as List<dynamic>)
        .map((e) => WishlistItemModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<WishlistItemModel> createWishlistItem({
    required String name,
    required String estimatedPrice,
    String category = 'Shopping',
    String priority = 'MEDIUM',
    String? desiredPurchaseDate,
    String? productUrl,
    String? notes,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/wishlist',
      body: {
        'name': name,
        'estimated_price': estimatedPrice,
        'category': category,
        'priority': priority,
        if (desiredPurchaseDate != null) 'desired_purchase_date': desiredPurchaseDate,
        if (productUrl != null && productUrl.isNotEmpty) 'product_url': productUrl,
        if (notes != null && notes.isNotEmpty) 'notes': notes,
      },
    );
    return WishlistItemModel.fromJson(res as Map<String, dynamic>);
  }

  Future<void> deleteWishlistItem(String itemId) async {
    await _apiClient.delete('$_prefix/wishlist/$itemId');
  }

  Future<AffordabilityAssessmentModel> assessWishlistAffordability(
    String itemId, {
    String? linkedJarId,
  }) async {
    final query = (linkedJarId != null && linkedJarId.isNotEmpty)
        ? '?linked_jar_id=${Uri.encodeComponent(linkedJarId)}'
        : '';
    final res = await _apiClient.get('$_prefix/wishlist/$itemId/affordability$query');
    return AffordabilityAssessmentModel.fromJson(res as Map<String, dynamic>);
  }

  Future<WishlistItemModel> completeWishlistPurchase(
    String itemId, {
    required String actualPrice,
    String category = 'Shopping',
    String? purchaseDate,
    String? notes,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/wishlist/$itemId/complete',
      body: {
        'actual_price': actualPrice,
        'category': category,
        if (purchaseDate != null) 'purchase_date': purchaseDate,
        if (notes != null && notes.isNotEmpty) 'notes': notes,
      },
    );
    return WishlistItemModel.fromJson(res as Map<String, dynamic>);
  }

  Future<List<PurchasePlanModel>> listPurchasePlans() async {
    final res = await _apiClient.get('$_prefix/purchases/plans');
    return (res as List<dynamic>)
        .map((e) => PurchasePlanModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  // ---------------------------------------------------------------------------
  // Feature 10: Challenges
  // ---------------------------------------------------------------------------

  Future<List<ChallengeCatalogItemModel>> getChallengesCatalog() async {
    final res = await _apiClient.get('$_prefix/challenges/catalog');
    return (res as List<dynamic>)
        .map((e) =>
            ChallengeCatalogItemModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<List<ChallengeModel>> listChallenges() async {
    final res = await _apiClient.get('$_prefix/challenges');
    return (res as List<dynamic>)
        .map((e) => ChallengeModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<ChallengeModel> createChallenge({
    String? templateKey,
    required String title,
    String? description,
    required String challengeType,
    required String targetAmount,
    String? category,
    required String startDate,
    required String endDate,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/challenges',
      body: {
        if (templateKey != null) 'template_key': templateKey,
        'title': title,
        if (description != null) 'description': description,
        'challenge_type': challengeType,
        'target_amount': targetAmount,
        if (category != null) 'category': category,
        'start_date': startDate,
        'end_date': endDate,
      },
    );
    return ChallengeModel.fromJson(res as Map<String, dynamic>);
  }

  Future<void> pauseChallenge(String id) async {
    await _apiClient.post('$_prefix/challenges/$id/pause');
  }

  Future<void> resumeChallenge(String id) async {
    await _apiClient.post('$_prefix/challenges/$id/resume');
  }

  Future<void> abandonChallenge(String id) async {
    await _apiClient.post('$_prefix/challenges/$id/abandon');
  }

  // ---------------------------------------------------------------------------
  // Feature 11: Savings Streaks
  // ---------------------------------------------------------------------------

  Future<List<StreakModel>> listStreaks() async {
    final res = await _apiClient.get('$_prefix/streaks');
    return (res as List<dynamic>)
        .map((e) => StreakModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<StreakModel> createStreak({
    required String name,
    required String cadence,
    required String minAmount,
    required String startDate,
    String? linkedJarId,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/streaks',
      body: {
        'name': name,
        'cadence': cadence,
        'min_amount': minAmount,
        'start_date': startDate,
        if (linkedJarId != null) 'linked_jar_id': linkedJarId,
      },
    );
    return StreakModel.fromJson(res as Map<String, dynamic>);
  }

  Future<void> pauseStreak(String id) async {
    await _apiClient.post('$_prefix/streaks/$id/pause');
  }

  Future<void> resumeStreak(String id) async {
    await _apiClient.post('$_prefix/streaks/$id/resume');
  }

  Future<void> endStreak(String id) async {
    await _apiClient.post('$_prefix/streaks/$id/end');
  }

  // ---------------------------------------------------------------------------
  // Feature 12: Financial Health Score
  // ---------------------------------------------------------------------------

  Future<HealthScoreModel> getHealthScore() async {
    final res = await _apiClient.get('$_prefix/health-score');
    return HealthScoreModel.fromJson(res as Map<String, dynamic>);
  }

  Future<HealthScoreModel> refreshHealthScore() async {
    final res = await _apiClient.post('$_prefix/health-score/refresh');
    return HealthScoreModel.fromJson(res as Map<String, dynamic>);
  }

  // ---------------------------------------------------------------------------
  // Feature 13: What-if Simulator
  // ---------------------------------------------------------------------------

  Future<List<SimulationModel>> listSimulations() async {
    final res = await _apiClient.get('$_prefix/simulations');
    return (res as List<dynamic>)
        .map((e) => SimulationModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<SimulationModel> createSimulation({
    required String name,
    required String scenarioType,
    required int durationMonths,
    required Map<String, dynamic> assumptions,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/simulations',
      body: {
        'name': name,
        'scenario_type': scenarioType,
        'duration_months': durationMonths,
        'assumptions': assumptions,
      },
    );
    return SimulationModel.fromJson(res as Map<String, dynamic>);
  }

  Future<void> deleteSimulation(String id) async {
    await _apiClient.delete('$_prefix/simulations/$id');
  }

  // ---------------------------------------------------------------------------
  // Feature 14: Purchase Affordability Checker
  // ---------------------------------------------------------------------------

  Future<AffordabilityAssessmentModel> assessPurchaseAffordability({
    required String purchaseName,
    required String purchasePrice,
    String recurringMonthlyCost = '0.00',
    int installmentMonths = 1,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/affordability/assess',
      body: {
        'purchase_name': purchaseName,
        'purchase_price': purchasePrice,
        'recurring_monthly_cost': recurringMonthlyCost,
        'installment_months': installmentMonths,
      },
    );
    return AffordabilityAssessmentModel.fromJson(res as Map<String, dynamic>);
  }

  // ---------------------------------------------------------------------------
  // Feature 15: Emergency Fund Tracker
  // ---------------------------------------------------------------------------

  Future<EmergencyFundModel> getEmergencyFund() async {
    final res = await _apiClient.get('$_prefix/emergency-fund');
    return EmergencyFundModel.fromJson(res as Map<String, dynamic>);
  }

  Future<EmergencyFundModel> setupEmergencyFund({
    required String name,
    required int targetCoverageMonths,
    required String monthlyEssentialExpenses,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/emergency-fund',
      body: {
        'name': name,
        'target_coverage_months': targetCoverageMonths,
        'monthly_essential_expenses': monthlyEssentialExpenses,
      },
    );
    return EmergencyFundModel.fromJson(res as Map<String, dynamic>);
  }

  Future<EmergencyFundModel> contributeEmergencyFund({
    required String amount,
    String? notes,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/emergency-fund/contributions',
      body: {
        'amount': amount,
        if (notes != null && notes.isNotEmpty) 'notes': notes,
      },
    );
    return EmergencyFundModel.fromJson(res as Map<String, dynamic>);
  }

  Future<EmergencyFundModel> withdrawEmergencyFund({
    required String amount,
    required String reason,
    String? notes,
  }) async {
    final res = await _apiClient.post(
      '$_prefix/emergency-fund/withdrawals',
      body: {
        'amount': amount,
        'reason': reason,
        if (notes != null && notes.isNotEmpty) 'notes': notes,
      },
    );
    return EmergencyFundModel.fromJson(res as Map<String, dynamic>);
  }

  // ---------------------------------------------------------------------------
  // Feature 16: Financial Journal
  // ---------------------------------------------------------------------------

  Future<List<JournalEntryModel>> listJournalEntries({
    String? search,
    String? entryType,
  }) async {
    final qp = <String, String>{};
    if (search != null && search.isNotEmpty) qp['search'] = search;
    if (entryType != null && entryType.isNotEmpty) {
      qp['entry_type'] = entryType;
    }
    final query = qp.isEmpty ? '' : '?${Uri(queryParameters: qp).query}';
    final res = await _apiClient.get('$_prefix/journal$query');
    return (res as List<dynamic>)
        .map((e) => JournalEntryModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<JournalEntryModel> createJournalEntry({
    required String title,
    required String body,
    String entryType = 'FREE_FORM',
    String? mood,
    List<String> tags = const [],
  }) async {
    final res = await _apiClient.post(
      '$_prefix/journal',
      body: {
        'title': title,
        'body': body,
        'entry_type': entryType,
        if (mood != null && mood.isNotEmpty) 'mood': mood,
        'tags': tags,
      },
    );
    return JournalEntryModel.fromJson(res as Map<String, dynamic>);
  }

  Future<void> archiveJournalEntry(String id) async {
    await _apiClient.post('$_prefix/journal/$id/archive');
  }

  Future<JournalEntryModel> updateJournalEntry(
    String id, {
    String? title,
    String? body,
    String? entryType,
    String? mood,
  }) async {
    final res = await _apiClient.patch(
      '$_prefix/journal/$id',
      body: {
        if (title != null) 'title': title,
        if (body != null) 'body': body,
        if (entryType != null) 'entry_type': entryType,
        if (mood != null) 'mood': mood,
      },
    );
    return JournalEntryModel.fromJson(res as Map<String, dynamic>);
  }

  Future<void> deleteJournalEntry(String id) async {
    await _apiClient.delete('$_prefix/journal/$id');
  }
}
