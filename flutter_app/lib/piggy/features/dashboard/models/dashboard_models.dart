enum ReportingPeriod {
  thisMonth('this_month', 'This Month'),
  lastMonth('last_month', 'Last Month'),
  last3Months('last_3_months', '3 Months'),
  last6Months('last_6_months', '6 Months'),
  thisYear('this_year', 'This Year');

  final String apiValue;
  final String label;
  const ReportingPeriod(this.apiValue, this.label);
}

class PeriodInfo {
  final String key;
  final String label;
  final String startDate;
  final String endDate;

  const PeriodInfo({
    required this.key,
    required this.label,
    required this.startDate,
    required this.endDate,
  });

  factory PeriodInfo.fromJson(Map<String, dynamic> json) {
    return PeriodInfo(
      key: json['key'] as String? ?? 'this_month',
      label: json['label'] as String? ?? 'This Month',
      startDate: json['start_date'] as String? ?? '',
      endDate: json['end_date'] as String? ?? '',
    );
  }
}

class BalanceSummary {
  final String availableBalance;
  final String emergencyFundBalance;
  final String totalIncomeAllTime;
  final String totalExpenseAllTime;
  final String openingBalanceTotal;
  final String currency;

  const BalanceSummary({
    required this.availableBalance,
    required this.emergencyFundBalance,
    required this.totalIncomeAllTime,
    required this.totalExpenseAllTime,
    required this.openingBalanceTotal,
    this.currency = 'INR',
  });

  factory BalanceSummary.fromJson(Map<String, dynamic> json) {
    return BalanceSummary(
      availableBalance: json['available_balance'] as String? ?? '0.00',
      emergencyFundBalance: json['emergency_fund_balance'] as String? ?? '0.00',
      totalIncomeAllTime: json['total_income_all_time'] as String? ?? '0.00',
      totalExpenseAllTime: json['total_expense_all_time'] as String? ?? '0.00',
      openingBalanceTotal: json['opening_balance_total'] as String? ?? '0.00',
      currency: json['currency'] as String? ?? 'INR',
    );
  }
}

class PeriodFinancialSummary {
  final String income;
  final String expenses;
  final String netSavings;
  final String savingsRate;
  final String previousPeriodIncome;
  final String previousPeriodExpenses;

  const PeriodFinancialSummary({
    required this.income,
    required this.expenses,
    required this.netSavings,
    required this.savingsRate,
    required this.previousPeriodIncome,
    required this.previousPeriodExpenses,
  });

  factory PeriodFinancialSummary.fromJson(Map<String, dynamic> json) {
    return PeriodFinancialSummary(
      income: json['income'] as String? ?? '0.00',
      expenses: json['expenses'] as String? ?? '0.00',
      netSavings: json['net_savings'] as String? ?? '0.00',
      savingsRate: json['savings_rate'] as String? ?? '0.00',
      previousPeriodIncome: json['previous_period_income'] as String? ?? '0.00',
      previousPeriodExpenses: json['previous_period_expenses'] as String? ?? '0.00',
    );
  }
}

class MonthlyChartPoint {
  final String monthKey;
  final String label;
  final String income;
  final String expenses;
  final String netSavings;

  const MonthlyChartPoint({
    required this.monthKey,
    required this.label,
    required this.income,
    required this.expenses,
    required this.netSavings,
  });

  double get incomeValue => double.tryParse(income) ?? 0.0;
  double get expensesValue => double.tryParse(expenses) ?? 0.0;

  factory MonthlyChartPoint.fromJson(Map<String, dynamic> json) {
    return MonthlyChartPoint(
      monthKey: json['month_key'] as String? ?? '',
      label: json['label'] as String? ?? '',
      income: json['income'] as String? ?? '0.00',
      expenses: json['expenses'] as String? ?? '0.00',
      netSavings: json['net_savings'] as String? ?? '0.00',
    );
  }
}

class SavingsJarModel {
  final String id;
  final String name;
  final String? description;
  final String targetAmount;
  final String savedAmount;
  final String remainingAmount;
  final String progressPct;
  final String? estimatedCompletionDate;
  final String? targetDate;
  final String? colorHex;
  final String jarStyle;
  final String status;

  const SavingsJarModel({
    required this.id,
    required this.name,
    this.description,
    required this.targetAmount,
    required this.savedAmount,
    this.remainingAmount = '0.00',
    required this.progressPct,
    this.estimatedCompletionDate,
    this.targetDate,
    this.colorHex,
    this.jarStyle = 'classic',
    required this.status,
  });

  double get progressFraction =>
      ((double.tryParse(progressPct) ?? 0.0) / 100.0).clamp(0.0, 1.0);

  factory SavingsJarModel.fromJson(Map<String, dynamic> json) {
    return SavingsJarModel(
      id: json['id'] as String,
      name: json['name'] as String? ?? '',
      description: json['description'] as String?,
      targetAmount: json['target_amount'] as String? ?? '0.00',
      savedAmount: json['saved_amount'] as String? ?? '0.00',
      remainingAmount: json['remaining_amount'] as String? ?? '0.00',
      progressPct: json['progress_pct'] as String? ?? '0.00',
      estimatedCompletionDate: json['estimated_completion_date'] as String?,
      targetDate: json['target_date'] as String?,
      colorHex: json['color_hex'] as String?,
      jarStyle: json['jar_style'] as String? ?? 'classic',
      status: json['status'] as String? ?? 'ACTIVE',
    );
  }
}

class JarActivityModel {
  final String id;
  final String jarId;
  final String activityType;
  final String amount;
  final String? note;
  final bool isReversed;
  final String createdAt;

  const JarActivityModel({
    required this.id,
    required this.jarId,
    required this.activityType,
    required this.amount,
    this.note,
    this.isReversed = false,
    required this.createdAt,
  });

  factory JarActivityModel.fromJson(Map<String, dynamic> json) {
    return JarActivityModel(
      id: json['id'] as String,
      jarId: json['jar_id'] as String? ?? '',
      activityType: json['activity_type'] as String? ?? 'CONTRIBUTION',
      amount: json['amount'] as String? ?? '0.00',
      note: json['note'] as String?,
      isReversed: json['is_reversed'] as bool? ?? false,
      createdAt: json['created_at'] as String? ?? '',
    );
  }
}

class JarMilestoneModel {
  final int percent;
  final bool reached;
  final String label;

  const JarMilestoneModel({
    required this.percent,
    required this.reached,
    required this.label,
  });

  factory JarMilestoneModel.fromJson(Map<String, dynamic> json) {
    return JarMilestoneModel(
      percent: json['percent'] as int? ?? 0,
      reached: json['reached'] as bool? ?? false,
      label: json['label'] as String? ?? '',
    );
  }
}

class JarProgressModel {
  final String jarId;
  final String savedAmount;
  final String targetAmount;
  final String remainingAmount;
  final String progressPct;
  final String contributionTotal;
  final String withdrawalTotal;
  final String averageContribution;
  final int? daysRemaining;
  final String? estimatedCompletionDate;
  final List<JarMilestoneModel> milestones;

  const JarProgressModel({
    required this.jarId,
    required this.savedAmount,
    required this.targetAmount,
    required this.remainingAmount,
    required this.progressPct,
    required this.contributionTotal,
    required this.withdrawalTotal,
    required this.averageContribution,
    this.daysRemaining,
    this.estimatedCompletionDate,
    required this.milestones,
  });

  factory JarProgressModel.fromJson(Map<String, dynamic> json) {
    final rawM = json['milestones'] as List<dynamic>? ?? [];
    return JarProgressModel(
      jarId: json['jar_id'] as String? ?? '',
      savedAmount: json['saved_amount'] as String? ?? '0.00',
      targetAmount: json['target_amount'] as String? ?? '0.00',
      remainingAmount: json['remaining_amount'] as String? ?? '0.00',
      progressPct: json['progress_pct'] as String? ?? '0.00',
      contributionTotal: json['contribution_total'] as String? ?? '0.00',
      withdrawalTotal: json['withdrawal_total'] as String? ?? '0.00',
      averageContribution: json['average_contribution'] as String? ?? '0.00',
      daysRemaining: json['days_remaining'] as int?,
      estimatedCompletionDate: json['estimated_completion_date'] as String?,
      milestones: rawM
          .map((e) => JarMilestoneModel.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class SavingsGoalsOverview {
  final int activeCount;
  final String totalSaved;
  final String totalTarget;
  final String overallProgressPct;
  final List<SavingsJarModel> jars;

  const SavingsGoalsOverview({
    required this.activeCount,
    required this.totalSaved,
    required this.totalTarget,
    required this.overallProgressPct,
    required this.jars,
  });

  factory SavingsGoalsOverview.fromJson(Map<String, dynamic> json) {
    final rawJars = (json['jars'] as List<dynamic>? ?? []);
    return SavingsGoalsOverview(
      activeCount: json['active_count'] as int? ?? 0,
      totalSaved: json['total_saved'] as String? ?? '0.00',
      totalTarget: json['total_target'] as String? ?? '0.00',
      overallProgressPct: json['overall_progress_pct'] as String? ?? '0.00',
      jars: rawJars
          .map((e) => SavingsJarModel.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class BudgetCategoryHighlight {
  final String category;
  final String? budgetAmount;
  final String actualSpending;
  final String? utilizationPct;
  final String status;

  const BudgetCategoryHighlight({
    required this.category,
    this.budgetAmount,
    required this.actualSpending,
    this.utilizationPct,
    required this.status,
  });

  factory BudgetCategoryHighlight.fromJson(Map<String, dynamic> json) {
    return BudgetCategoryHighlight(
      category: json['category'] as String? ?? '',
      budgetAmount: json['budget_amount'] as String?,
      actualSpending: json['actual_spending'] as String? ?? '0.00',
      utilizationPct: json['utilization_pct'] as String?,
      status: json['status'] as String? ?? 'UNBUDGETED',
    );
  }
}

class BudgetOverviewModel {
  final bool hasBudget;
  final String periodMonth;
  final String overallBudget;
  final String actualSpending;
  final String remainingAmount;
  final String utilizationPct;
  final String warningState;
  final List<BudgetCategoryHighlight> categoryHighlights;

  const BudgetOverviewModel({
    required this.hasBudget,
    required this.periodMonth,
    required this.overallBudget,
    required this.actualSpending,
    required this.remainingAmount,
    required this.utilizationPct,
    required this.warningState,
    required this.categoryHighlights,
  });

  factory BudgetOverviewModel.fromJson(Map<String, dynamic> json) {
    final rawHighlights = (json['category_highlights'] as List<dynamic>? ?? []);
    return BudgetOverviewModel(
      hasBudget: json['has_budget'] as bool? ?? false,
      periodMonth: json['period_month'] as String? ?? '',
      overallBudget: json['overall_budget'] as String? ?? '0.00',
      actualSpending: json['actual_spending'] as String? ?? '0.00',
      remainingAmount: json['remaining_amount'] as String? ?? '0.00',
      utilizationPct: json['utilization_pct'] as String? ?? '0.00',
      warningState: json['warning_state'] as String? ?? 'UNSET',
      categoryHighlights: rawHighlights
          .map((e) => BudgetCategoryHighlight.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class BillModel {
  final String id;
  final String name;
  final String amount;
  final String dueDate;
  final String status;
  final String effectiveStatus;
  final int daysUntilDue;
  final String? category;
  final String? notes;

  const BillModel({
    required this.id,
    required this.name,
    required this.amount,
    required this.dueDate,
    required this.status,
    required this.effectiveStatus,
    required this.daysUntilDue,
    this.category,
    this.notes,
  });

  factory BillModel.fromJson(Map<String, dynamic> json) {
    return BillModel(
      id: json['id'] as String,
      name: json['name'] as String? ?? '',
      amount: json['amount'] as String? ?? '0.00',
      dueDate: json['due_date'] as String? ?? '',
      status: json['status'] as String? ?? 'SCHEDULED',
      effectiveStatus: json['effective_status'] as String? ?? 'SCHEDULED',
      daysUntilDue: json['days_until_due'] as int? ?? 0,
      category: json['category'] as String?,
      notes: json['notes'] as String?,
    );
  }
}

class TransactionModel {
  final String id;
  final String title;
  final String amount;
  final String currency;
  final String transactionType;
  final String category;
  final String? categoryId;
  final String? subcategoryId;
  final String? subcategory;
  final String? paymentMethod;
  final String transactionDate;
  final String? transactionTime;
  final String? notes;
  final int attachmentCount;
  final bool isSimulated;

  const TransactionModel({
    required this.id,
    required this.title,
    required this.amount,
    this.currency = 'INR',
    required this.transactionType,
    required this.category,
    this.categoryId,
    this.subcategoryId,
    this.subcategory,
    this.paymentMethod,
    required this.transactionDate,
    this.transactionTime,
    this.notes,
    this.attachmentCount = 0,
    this.isSimulated = false,
  });

  bool get isIncome => transactionType == 'INCOME';
  bool get isExpense => transactionType == 'EXPENSE';

  factory TransactionModel.fromJson(Map<String, dynamic> json) {
    return TransactionModel(
      id: json['id'] as String,
      title: json['title'] as String? ?? '',
      amount: json['amount'] as String? ?? '0.00',
      currency: json['currency'] as String? ?? 'INR',
      transactionType: json['transaction_type'] as String? ?? 'EXPENSE',
      category: json['category'] as String? ?? 'Other',
      categoryId: json['category_id'] as String?,
      subcategoryId: json['subcategory_id'] as String?,
      subcategory: json['subcategory'] as String?,
      paymentMethod: json['payment_method'] as String?,
      transactionDate: json['transaction_date'] as String? ?? '',
      transactionTime: json['transaction_time'] as String?,
      notes: json['notes'] as String?,
      attachmentCount: json['attachment_count'] as int? ?? 0,
      isSimulated: json['is_simulated'] as bool? ?? false,
    );
  }
}

class SubcategoryModel {
  final String id;
  final String categoryId;
  final String name;

  const SubcategoryModel({
    required this.id,
    required this.categoryId,
    required this.name,
  });

  factory SubcategoryModel.fromJson(Map<String, dynamic> json) {
    return SubcategoryModel(
      id: json['id'] as String,
      categoryId: json['category_id'] as String? ?? '',
      name: json['name'] as String? ?? '',
    );
  }
}

class CategoryModel {
  final String id;
  final String name;
  final String transactionType;
  final String iconName;
  final String colorHex;
  final bool isBuiltin;
  final List<SubcategoryModel> subcategories;

  const CategoryModel({
    required this.id,
    required this.name,
    required this.transactionType,
    required this.iconName,
    required this.colorHex,
    required this.isBuiltin,
    this.subcategories = const [],
  });

  factory CategoryModel.fromJson(Map<String, dynamic> json) {
    final rawSubs = json['subcategories'] as List<dynamic>? ?? [];
    return CategoryModel(
      id: json['id'] as String,
      name: json['name'] as String? ?? '',
      transactionType: json['transaction_type'] as String? ?? 'EXPENSE',
      iconName: json['icon_name'] as String? ?? 'category',
      colorHex: json['color_hex'] as String? ?? '#F4A6B7',
      isBuiltin: json['is_builtin'] as bool? ?? true,
      subcategories: rawSubs
          .map((e) => SubcategoryModel.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class AttachmentModel {
  final String id;
  final String transactionId;
  final String filename;
  final String contentType;
  final int sizeBytes;
  final String createdAt;

  const AttachmentModel({
    required this.id,
    required this.transactionId,
    required this.filename,
    required this.contentType,
    required this.sizeBytes,
    required this.createdAt,
  });

  factory AttachmentModel.fromJson(Map<String, dynamic> json) {
    return AttachmentModel(
      id: json['id'] as String,
      transactionId: json['transaction_id'] as String? ?? '',
      filename: json['filename'] as String? ?? '',
      contentType: json['content_type'] as String? ?? 'application/octet-stream',
      sizeBytes: json['size_bytes'] as int? ?? 0,
      createdAt: json['created_at'] as String? ?? '',
    );
  }
}

class FinancialInsightModel {
  final String id;
  final String title;
  final String description;
  final String severity;
  final String category;

  const FinancialInsightModel({
    required this.id,
    required this.title,
    required this.description,
    required this.severity,
    required this.category,
  });

  factory FinancialInsightModel.fromJson(Map<String, dynamic> json) {
    return FinancialInsightModel(
      id: json['id'] as String? ?? '',
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      severity: json['severity'] as String? ?? 'INFO',
      category: json['category'] as String? ?? 'SAVINGS',
    );
  }
}

class PiggyDashboardData {
  final String currency;
  final String locale;
  final String referenceDate;
  final PeriodInfo period;
  final BalanceSummary balance;
  final PeriodFinancialSummary summaries;
  final List<MonthlyChartPoint> chartSeries;
  final SavingsGoalsOverview savingsGoals;
  final BudgetOverviewModel budget;
  final List<BillModel> upcomingBills;
  final List<TransactionModel> recentTransactions;
  final List<FinancialInsightModel> insights;
  final int notificationsUnreadCount;
  final Map<String, String> categoryBreakdown;

  const PiggyDashboardData({
    required this.currency,
    required this.locale,
    required this.referenceDate,
    required this.period,
    required this.balance,
    required this.summaries,
    required this.chartSeries,
    required this.savingsGoals,
    required this.budget,
    required this.upcomingBills,
    required this.recentTransactions,
    required this.insights,
    required this.notificationsUnreadCount,
    required this.categoryBreakdown,
  });

  factory PiggyDashboardData.fromJson(Map<String, dynamic> json) {
    final rawChart = json['chart_series'] as List<dynamic>? ?? [];
    final rawBills = json['upcoming_bills'] as List<dynamic>? ?? [];
    final rawTx = json['recent_transactions'] as List<dynamic>? ?? [];
    final rawInsights = json['insights'] as List<dynamic>? ?? [];
    final rawCats = json['category_breakdown'] as Map<String, dynamic>? ?? {};

    return PiggyDashboardData(
      currency: json['currency'] as String? ?? 'INR',
      locale: json['locale'] as String? ?? 'en-IN',
      referenceDate: json['reference_date'] as String? ?? '',
      period: PeriodInfo.fromJson(json['period'] as Map<String, dynamic>? ?? {}),
      balance: BalanceSummary.fromJson(json['balance'] as Map<String, dynamic>? ?? {}),
      summaries: PeriodFinancialSummary.fromJson(
          json['summaries'] as Map<String, dynamic>? ?? {}),
      chartSeries: rawChart
          .map((e) => MonthlyChartPoint.fromJson(e as Map<String, dynamic>))
          .toList(),
      savingsGoals: SavingsGoalsOverview.fromJson(
          json['savings_goals'] as Map<String, dynamic>? ?? {}),
      budget: BudgetOverviewModel.fromJson(
          json['budget'] as Map<String, dynamic>? ?? {}),
      upcomingBills: rawBills
          .map((e) => BillModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      recentTransactions: rawTx
          .map((e) => TransactionModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      insights: rawInsights
          .map((e) => FinancialInsightModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      notificationsUnreadCount: json['notifications_unread_count'] as int? ?? 0,
      categoryBreakdown:
          rawCats.map((k, v) => MapEntry(k, v?.toString() ?? '0.00')),
    );
  }
}



class BudgetCategorySummaryModel {
  final String? categoryId;
  final String category;
  final String originalLimit;
  final String rolloverAmount;
  final String effectiveLimit;
  final String actualSpending;
  final String remainingAmount;
  final String utilizationPct;
  final int transactionCount;
  final String status;

  const BudgetCategorySummaryModel({
    this.categoryId,
    required this.category,
    required this.originalLimit,
    this.rolloverAmount = '0.00',
    required this.effectiveLimit,
    required this.actualSpending,
    required this.remainingAmount,
    required this.utilizationPct,
    this.transactionCount = 0,
    required this.status,
  });

  double get progressFraction =>
      ((double.tryParse(utilizationPct) ?? 0.0) / 100.0).clamp(0.0, 1.0);

  factory BudgetCategorySummaryModel.fromJson(Map<String, dynamic> json) {
    return BudgetCategorySummaryModel(
      categoryId: json['category_id'] as String?,
      category: json['category'] as String? ?? '',
      originalLimit: json['original_limit'] as String? ?? '0.00',
      rolloverAmount: json['rollover_amount'] as String? ?? '0.00',
      effectiveLimit: json['effective_limit'] as String? ?? '0.00',
      actualSpending: json['actual_spending'] as String? ?? '0.00',
      remainingAmount: json['remaining_amount'] as String? ?? '0.00',
      utilizationPct: json['utilization_pct'] as String? ?? '0.00',
      transactionCount: json['transaction_count'] as int? ?? 0,
      status: json['status'] as String? ?? 'HEALTHY',
    );
  }
}

class BudgetAlertModel {
  final String id;
  final String category;
  final int thresholdPct;
  final String message;
  final String createdAt;

  const BudgetAlertModel({
    required this.id,
    required this.category,
    required this.thresholdPct,
    required this.message,
    required this.createdAt,
  });

  factory BudgetAlertModel.fromJson(Map<String, dynamic> json) {
    return BudgetAlertModel(
      id: json['id'] as String? ?? '',
      category: json['category'] as String? ?? 'OVERALL',
      thresholdPct: json['threshold_pct'] as int? ?? 0,
      message: json['message'] as String? ?? '',
      createdAt: json['created_at'] as String? ?? '',
    );
  }
}

class BudgetHistoryModel {
  final String id;
  final String periodKey;
  final String startDate;
  final String endDate;
  final String originalLimit;
  final String rolloverAmount;
  final String effectiveLimit;
  final String actualSpending;
  final String remainingAmount;
  final String overspending;
  final String status;

  const BudgetHistoryModel({
    required this.id,
    required this.periodKey,
    required this.startDate,
    required this.endDate,
    required this.originalLimit,
    required this.rolloverAmount,
    required this.effectiveLimit,
    required this.actualSpending,
    required this.remainingAmount,
    required this.overspending,
    required this.status,
  });

  factory BudgetHistoryModel.fromJson(Map<String, dynamic> json) {
    return BudgetHistoryModel(
      id: json['id'] as String? ?? '',
      periodKey: json['period_key'] as String? ?? '',
      startDate: json['start_date'] as String? ?? '',
      endDate: json['end_date'] as String? ?? '',
      originalLimit: json['original_limit'] as String? ?? '0.00',
      rolloverAmount: json['rollover_amount'] as String? ?? '0.00',
      effectiveLimit: json['effective_limit'] as String? ?? '0.00',
      actualSpending: json['actual_spending'] as String? ?? '0.00',
      remainingAmount: json['remaining_amount'] as String? ?? '0.00',
      overspending: json['overspending'] as String? ?? '0.00',
      status: json['status'] as String? ?? 'COMPLETED',
    );
  }
}

class BudgetPlanModel {
  final String id;
  final String name;
  final String budgetType;
  final String periodType;
  final String startDate;
  final String endDate;
  final String originalLimit;
  final String rolloverPolicy;
  final String rolloverAmount;
  final String effectiveLimit;
  final String actualSpending;
  final String remainingAmount;
  final String utilizationPct;
  final int transactionCount;
  final String avgDailySpending;
  final int remainingDays;
  final String recommendedDailyAllowance;
  final String projectedEndSpending;
  final String previousPeriodSpending;
  final String status;
  final List<BudgetCategorySummaryModel> categorySummaries;
  final List<BudgetAlertModel> alerts;

  const BudgetPlanModel({
    required this.id,
    required this.name,
    required this.budgetType,
    required this.periodType,
    required this.startDate,
    required this.endDate,
    required this.originalLimit,
    required this.rolloverPolicy,
    required this.rolloverAmount,
    required this.effectiveLimit,
    required this.actualSpending,
    required this.remainingAmount,
    required this.utilizationPct,
    required this.transactionCount,
    required this.avgDailySpending,
    required this.remainingDays,
    required this.recommendedDailyAllowance,
    required this.projectedEndSpending,
    required this.previousPeriodSpending,
    required this.status,
    this.categorySummaries = const [],
    this.alerts = const [],
  });

  double get progressFraction =>
      ((double.tryParse(utilizationPct) ?? 0.0) / 100.0).clamp(0.0, 1.0);

  factory BudgetPlanModel.fromJson(Map<String, dynamic> json) {
    final rawCats = json['category_summaries'] as List<dynamic>? ?? [];
    final rawAlerts = json['alerts'] as List<dynamic>? ?? [];
    return BudgetPlanModel(
      id: json['id'] as String? ?? '',
      name: json['name'] as String? ?? '',
      budgetType: json['budget_type'] as String? ?? 'COMBINED',
      periodType: json['period_type'] as String? ?? 'MONTHLY',
      startDate: json['start_date'] as String? ?? '',
      endDate: json['end_date'] as String? ?? '',
      originalLimit: json['original_limit'] as String? ?? '0.00',
      rolloverPolicy: json['rollover_policy'] as String? ?? 'NONE',
      rolloverAmount: json['rollover_amount'] as String? ?? '0.00',
      effectiveLimit: json['effective_limit'] as String? ?? '0.00',
      actualSpending: json['actual_spending'] as String? ?? '0.00',
      remainingAmount: json['remaining_amount'] as String? ?? '0.00',
      utilizationPct: json['utilization_pct'] as String? ?? '0.00',
      transactionCount: json['transaction_count'] as int? ?? 0,
      avgDailySpending: json['avg_daily_spending'] as String? ?? '0.00',
      remainingDays: json['remaining_days'] as int? ?? 0,
      recommendedDailyAllowance: json['recommended_daily_allowance'] as String? ?? '0.00',
      projectedEndSpending: json['projected_end_spending'] as String? ?? '0.00',
      previousPeriodSpending: json['previous_period_spending'] as String? ?? '0.00',
      status: json['status'] as String? ?? 'HEALTHY',
      categorySummaries: rawCats
          .map((e) => BudgetCategorySummaryModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      alerts: rawAlerts
          .map((e) => BudgetAlertModel.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}


class CalendarEventModel {
  final String eventId;
  final String eventType; // INCOME | EXPENSE | BILL | BUDGET | SAVINGS_MILESTONE | REMINDER
  final String title;
  final String? description;
  final String eventDate;
  final String? eventTime;
  final String? amount;
  final String status;
  final String sourceEntityType;
  final String sourceEntityId;
  final String? category;
  final bool isActual;
  final int? daysUntil;

  const CalendarEventModel({
    required this.eventId,
    required this.eventType,
    required this.title,
    this.description,
    required this.eventDate,
    this.eventTime,
    this.amount,
    required this.status,
    required this.sourceEntityType,
    required this.sourceEntityId,
    this.category,
    required this.isActual,
    this.daysUntil,
  });

  factory CalendarEventModel.fromJson(Map<String, dynamic> json) {
    return CalendarEventModel(
      eventId: json['event_id'] as String? ?? '',
      eventType: json['event_type'] as String? ?? 'EXPENSE',
      title: json['title'] as String? ?? '',
      description: json['description'] as String?,
      eventDate: json['event_date'] as String? ?? '',
      eventTime: json['event_time'] as String?,
      amount: json['amount'] as String?,
      status: json['status'] as String? ?? '',
      sourceEntityType: json['source_entity_type'] as String? ?? '',
      sourceEntityId: json['source_entity_id'] as String? ?? '',
      category: json['category'] as String?,
      isActual: json['is_actual'] as bool? ?? false,
      daysUntil: json['days_until'] as int?,
    );
  }
}

class CalendarDaySummaryModel {
  final String targetDate;
  final String actualIncome;
  final String actualExpenses;
  final String netCashFlow;
  final int incomeCount;
  final int expenseCount;
  final int billsDueCount;
  final String outstandingBillAmount;
  final List<CalendarEventModel> events;

  const CalendarDaySummaryModel({
    required this.targetDate,
    required this.actualIncome,
    required this.actualExpenses,
    required this.netCashFlow,
    required this.incomeCount,
    required this.expenseCount,
    required this.billsDueCount,
    required this.outstandingBillAmount,
    this.events = const [],
  });

  factory CalendarDaySummaryModel.fromJson(Map<String, dynamic> json) {
    final rawEvents = json['events'] as List<dynamic>? ?? [];
    return CalendarDaySummaryModel(
      targetDate: json['target_date'] as String? ?? '',
      actualIncome: json['actual_income'] as String? ?? '0.00',
      actualExpenses: json['actual_expenses'] as String? ?? '0.00',
      netCashFlow: json['net_cash_flow'] as String? ?? '0.00',
      incomeCount: json['income_count'] as int? ?? 0,
      expenseCount: json['expense_count'] as int? ?? 0,
      billsDueCount: json['bills_due_count'] as int? ?? 0,
      outstandingBillAmount: json['outstanding_bill_amount'] as String? ?? '0.00',
      events: rawEvents
          .map((e) => CalendarEventModel.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}


class AnalyticsSummaryModel {
  final String totalIncome;
  final String totalExpenses;
  final String netSavings;
  final String? savingsRate;
  final String avgDailyExpenses;
  final String avgTransactionAmount;
  final int incomeCount;
  final int expenseCount;
  final String? incomeChangePct;
  final String? expenseChangePct;
  final String? savingsRateDiffPp;

  const AnalyticsSummaryModel({
    required this.totalIncome,
    required this.totalExpenses,
    required this.netSavings,
    this.savingsRate,
    required this.avgDailyExpenses,
    required this.avgTransactionAmount,
    required this.incomeCount,
    required this.expenseCount,
    this.incomeChangePct,
    this.expenseChangePct,
    this.savingsRateDiffPp,
  });

  factory AnalyticsSummaryModel.fromJson(Map<String, dynamic> json) {
    return AnalyticsSummaryModel(
      totalIncome: json['total_income'] as String? ?? '0.00',
      totalExpenses: json['total_expenses'] as String? ?? '0.00',
      netSavings: json['net_savings'] as String? ?? '0.00',
      savingsRate: json['savings_rate'] as String?,
      avgDailyExpenses: json['avg_daily_expenses'] as String? ?? '0.00',
      avgTransactionAmount: json['avg_transaction_amount'] as String? ?? '0.00',
      incomeCount: json['income_count'] as int? ?? 0,
      expenseCount: json['expense_count'] as int? ?? 0,
      incomeChangePct: json['income_change_pct'] as String?,
      expenseChangePct: json['expense_change_pct'] as String?,
      savingsRateDiffPp: json['savings_rate_diff_pp'] as String?,
    );
  }
}

class AnalyticsTrendPointModel {
  final String key;
  final String label;
  final String income;
  final String expenses;
  final String netCashFlow;

  const AnalyticsTrendPointModel({
    required this.key,
    required this.label,
    required this.income,
    required this.expenses,
    required this.netCashFlow,
  });

  double get incomeValue => double.tryParse(income) ?? 0.0;
  double get expensesValue => double.tryParse(expenses) ?? 0.0;

  factory AnalyticsTrendPointModel.fromJson(Map<String, dynamic> json) {
    return AnalyticsTrendPointModel(
      key: json['key'] as String? ?? '',
      label: json['label'] as String? ?? '',
      income: json['income'] as String? ?? '0.00',
      expenses: json['expenses'] as String? ?? '0.00',
      netCashFlow: json['net_cash_flow'] as String? ?? '0.00',
    );
  }
}

class AnalyticsCategoryItemModel {
  final String category;
  final String amount;
  final String sharePct;
  final int transactionCount;

  const AnalyticsCategoryItemModel({
    required this.category,
    required this.amount,
    required this.sharePct,
    required this.transactionCount,
  });

  double get shareFraction =>
      ((double.tryParse(sharePct) ?? 0.0) / 100.0).clamp(0.0, 1.0);

  factory AnalyticsCategoryItemModel.fromJson(Map<String, dynamic> json) {
    return AnalyticsCategoryItemModel(
      category: json['category'] as String? ?? 'Uncategorized',
      amount: json['amount'] as String? ?? '0.00',
      sharePct: json['share_pct'] as String? ?? '0.00',
      transactionCount: json['transaction_count'] as int? ?? 0,
    );
  }
}

class AnalyticsOverviewModel {
  final String startDate;
  final String endDate;
  final String aggregation;
  final AnalyticsSummaryModel summary;
  final List<AnalyticsTrendPointModel> trends;
  final List<AnalyticsCategoryItemModel> categories;
  final List<TransactionModel> topExpenses;
  final List<FinancialInsightModel> insights;

  const AnalyticsOverviewModel({
    required this.startDate,
    required this.endDate,
    required this.aggregation,
    required this.summary,
    this.trends = const [],
    this.categories = const [],
    this.topExpenses = const [],
    this.insights = const [],
  });

  factory AnalyticsOverviewModel.fromJson(Map<String, dynamic> json) {
    return AnalyticsOverviewModel(
      startDate: json['start_date'] as String? ?? '',
      endDate: json['end_date'] as String? ?? '',
      aggregation: json['aggregation'] as String? ?? 'daily',
      summary: AnalyticsSummaryModel.fromJson(
          json['summary'] as Map<String, dynamic>? ?? {}),
      trends: (json['trends'] as List<dynamic>? ?? [])
          .map((e) => AnalyticsTrendPointModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      categories: (json['categories'] as List<dynamic>? ?? [])
          .map((e) => AnalyticsCategoryItemModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      topExpenses: (json['top_expenses'] as List<dynamic>? ?? [])
          .map((e) => TransactionModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      insights: (json['insights'] as List<dynamic>? ?? [])
          .map((e) => FinancialInsightModel.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}


class RecurringScheduleModel {
  final String id;
  final String title;
  final String transactionType;
  final String amount;
  final String category;
  final String? paymentMethod;
  final String frequency;
  final String startDate;
  final String nextOccurrenceDate;
  final String postingMode;
  final String status;

  const RecurringScheduleModel({
    required this.id,
    required this.title,
    required this.transactionType,
    required this.amount,
    required this.category,
    this.paymentMethod,
    required this.frequency,
    required this.startDate,
    required this.nextOccurrenceDate,
    required this.postingMode,
    required this.status,
  });

  factory RecurringScheduleModel.fromJson(Map<String, dynamic> json) {
    return RecurringScheduleModel(
      id: json['id'] as String? ?? '',
      title: json['title'] as String? ?? '',
      transactionType: json['transaction_type'] as String? ?? 'EXPENSE',
      amount: json['amount'] as String? ?? '0.00',
      category: json['category'] as String? ?? 'Other',
      paymentMethod: json['payment_method'] as String?,
      frequency: json['frequency'] as String? ?? 'MONTHLY',
      startDate: json['start_date'] as String? ?? '',
      nextOccurrenceDate: json['next_occurrence_date'] as String? ?? '',
      postingMode: json['posting_mode'] as String? ?? 'REQUIRE_CONFIRMATION',
      status: json['status'] as String? ?? 'ACTIVE',
    );
  }
}

class RecurringOccurrenceModel {
  final String id;
  final String scheduleId;
  final String occurrenceDate;
  final String amount;
  final String status;
  final String? linkedTransactionId;
  final String? scheduleTitle;
  final String? transactionType;
  final String? category;

  const RecurringOccurrenceModel({
    required this.id,
    required this.scheduleId,
    required this.occurrenceDate,
    required this.amount,
    required this.status,
    this.linkedTransactionId,
    this.scheduleTitle,
    this.transactionType,
    this.category,
  });

  factory RecurringOccurrenceModel.fromJson(Map<String, dynamic> json) {
    return RecurringOccurrenceModel(
      id: json['id'] as String? ?? '',
      scheduleId: json['schedule_id'] as String? ?? '',
      occurrenceDate: json['occurrence_date'] as String? ?? '',
      amount: json['amount'] as String? ?? '0.00',
      status: json['status'] as String? ?? 'PENDING_APPROVAL',
      linkedTransactionId: json['linked_transaction_id'] as String?,
      scheduleTitle: json['schedule_title'] as String?,
      transactionType: json['transaction_type'] as String?,
      category: json['category'] as String?,
    );
  }
}

class IntelligenceInsightModel {
  final String id;
  final String insightType;
  final String category;
  final String severity;
  final String title;
  final String description;
  final Map<String, dynamic> supportingMetrics;
  final String recommendation;
  final String periodLabel;
  final String confidence;
  final String status;
  final bool isRead;

  const IntelligenceInsightModel({
    required this.id,
    required this.insightType,
    required this.category,
    required this.severity,
    required this.title,
    required this.description,
    required this.supportingMetrics,
    required this.recommendation,
    required this.periodLabel,
    required this.confidence,
    required this.status,
    required this.isRead,
  });

  factory IntelligenceInsightModel.fromJson(Map<String, dynamic> json) {
    return IntelligenceInsightModel(
      id: json['id'] as String? ?? '',
      insightType: json['insight_type'] as String? ?? '',
      category: json['category'] as String? ?? 'SPENDING',
      severity: json['severity'] as String? ?? 'INFO',
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      supportingMetrics:
          (json['supporting_metrics'] as Map<String, dynamic>?) ?? const {},
      recommendation: json['recommendation'] as String? ?? '',
      periodLabel: json['period_label'] as String? ?? '',
      confidence: json['confidence'] as String? ?? 'HIGH',
      status: json['status'] as String? ?? 'ACTIVE',
      isRead: json['is_read'] as bool? ?? false,
    );
  }
}

class IntelligenceOverviewModel {
  final String periodLabel;
  final bool hasSufficientData;
  final String? insufficientDataMessage;
  final int totalActiveInsights;
  final int criticalCount;
  final int warningCount;
  final int positiveCount;
  final int infoCount;
  final List<IntelligenceInsightModel> insights;
  final String lastRefreshedAt;

  const IntelligenceOverviewModel({
    required this.periodLabel,
    required this.hasSufficientData,
    this.insufficientDataMessage,
    required this.totalActiveInsights,
    required this.criticalCount,
    required this.warningCount,
    required this.positiveCount,
    required this.infoCount,
    required this.insights,
    required this.lastRefreshedAt,
  });

  factory IntelligenceOverviewModel.fromJson(Map<String, dynamic> json) {
    final list = (json['insights'] as List<dynamic>? ?? [])
        .map((e) => IntelligenceInsightModel.fromJson(e as Map<String, dynamic>))
        .toList();
    return IntelligenceOverviewModel(
      periodLabel: json['period_label'] as String? ?? '',
      hasSufficientData: json['has_sufficient_data'] as bool? ?? false,
      insufficientDataMessage: json['insufficient_data_message'] as String?,
      totalActiveInsights: json['total_active_insights'] as int? ?? 0,
      criticalCount: json['critical_count'] as int? ?? 0,
      warningCount: json['warning_count'] as int? ?? 0,
      positiveCount: json['positive_count'] as int? ?? 0,
      infoCount: json['info_count'] as int? ?? 0,
      insights: list,
      lastRefreshedAt: json['last_refreshed_at'] as String? ?? '',
    );
  }
}

class AIExplanationModel {
  final String insightId;
  final bool aiAvailable;
  final String? provider;
  final String explanation;
  final bool isAiGenerated;

  const AIExplanationModel({
    required this.insightId,
    required this.aiAvailable,
    this.provider,
    required this.explanation,
    required this.isAiGenerated,
  });

  factory AIExplanationModel.fromJson(Map<String, dynamic> json) {
    return AIExplanationModel(
      insightId: json['insight_id'] as String? ?? '',
      aiAvailable: json['ai_available'] as bool? ?? false,
      provider: json['provider'] as String?,
      explanation: json['explanation'] as String? ?? '',
      isAiGenerated: json['is_ai_generated'] as bool? ?? false,
    );
  }
}

class WishlistItemModel {
  final String id;
  final String name;
  final String? description;
  final String? productUrl;
  final String estimatedPrice;
  final String category;
  final String priority;
  final String? desiredPurchaseDate;
  final String? notes;
  final String status;
  final String? actualPrice;
  final String? linkedTransactionId;

  const WishlistItemModel({
    required this.id,
    required this.name,
    this.description,
    this.productUrl,
    required this.estimatedPrice,
    required this.category,
    required this.priority,
    this.desiredPurchaseDate,
    this.notes,
    required this.status,
    this.actualPrice,
    this.linkedTransactionId,
  });

  factory WishlistItemModel.fromJson(Map<String, dynamic> json) {
    return WishlistItemModel(
      id: json['id'] as String? ?? '',
      name: json['name'] as String? ?? '',
      description: json['description'] as String?,
      productUrl: json['product_url'] as String?,
      estimatedPrice: json['estimated_price'] as String? ?? '0.00',
      category: json['category'] as String? ?? 'Shopping',
      priority: json['priority'] as String? ?? 'MEDIUM',
      desiredPurchaseDate: json['desired_purchase_date'] as String?,
      notes: json['notes'] as String?,
      status: json['status'] as String? ?? 'WISHLIST',
      actualPrice: json['actual_price'] as String?,
      linkedTransactionId: json['linked_transaction_id'] as String?,
    );
  }
}

class PurchasePlanModel {
  final String id;
  final String wishlistItemId;
  final String? itemName;
  final String targetAmount;
  final String? plannedDate;
  final String priority;
  final String? linkedJarId;
  final String jarSavedAmount;
  final String remainingAmount;
  final String progressPct;
  final String status;

  const PurchasePlanModel({
    required this.id,
    required this.wishlistItemId,
    this.itemName,
    required this.targetAmount,
    this.plannedDate,
    required this.priority,
    this.linkedJarId,
    required this.jarSavedAmount,
    required this.remainingAmount,
    required this.progressPct,
    required this.status,
  });

  factory PurchasePlanModel.fromJson(Map<String, dynamic> json) {
    return PurchasePlanModel(
      id: json['id'] as String? ?? '',
      wishlistItemId: json['wishlist_item_id'] as String? ?? '',
      itemName: json['item_name'] as String?,
      targetAmount: json['target_amount'] as String? ?? '0.00',
      plannedDate: json['planned_date'] as String?,
      priority: json['priority'] as String? ?? 'MEDIUM',
      linkedJarId: json['linked_jar_id'] as String?,
      jarSavedAmount: json['jar_saved_amount'] as String? ?? '0.00',
      remainingAmount: json['remaining_amount'] as String? ?? '0.00',
      progressPct: json['progress_pct'] as String? ?? '0.00',
      status: json['status'] as String? ?? 'ACTIVE',
    );
  }
}

class AffordabilityAssessmentModel {
  final String wishlistItemId;
  final String estimatedPrice;
  final String availableBalance;
  final String linkedJarBalance;
  final String upcomingBillsTotal;
  final String pendingRecurringTotal;
  final String remainingProjectedBalance;
  final String outcome;
  final String explanation;
  final String limitations;

  const AffordabilityAssessmentModel({
    required this.wishlistItemId,
    required this.estimatedPrice,
    required this.availableBalance,
    required this.linkedJarBalance,
    required this.upcomingBillsTotal,
    required this.pendingRecurringTotal,
    required this.remainingProjectedBalance,
    required this.outcome,
    required this.explanation,
    required this.limitations,
  });

  factory AffordabilityAssessmentModel.fromJson(Map<String, dynamic> json) {
    return AffordabilityAssessmentModel(
      wishlistItemId: json['wishlist_item_id'] as String? ?? '',
      estimatedPrice: json['estimated_price'] as String? ?? '0.00',
      availableBalance: json['available_balance'] as String? ?? '0.00',
      linkedJarBalance: json['linked_jar_balance'] as String? ?? '0.00',
      upcomingBillsTotal: json['upcoming_bills_total'] as String? ?? '0.00',
      pendingRecurringTotal:
          json['pending_recurring_total'] as String? ?? '0.00',
      remainingProjectedBalance:
          json['remaining_projected_balance'] as String? ?? '0.00',
      outcome: json['outcome'] as String? ?? 'INSUFFICIENT_DATA',
      explanation: json['explanation'] as String? ?? '',
      limitations: json['limitations'] as String? ?? '',
    );
  }
}

class ChallengeCatalogItemModel {
  final String templateKey;
  final String title;
  final String description;
  final String challengeType;
  final String suggestedTargetAmount;
  final int suggestedDays;
  final String? category;

  const ChallengeCatalogItemModel({
    required this.templateKey,
    required this.title,
    required this.description,
    required this.challengeType,
    required this.suggestedTargetAmount,
    required this.suggestedDays,
    this.category,
  });

  factory ChallengeCatalogItemModel.fromJson(Map<String, dynamic> json) {
    return ChallengeCatalogItemModel(
      templateKey: json['template_key'] as String? ?? '',
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      challengeType: json['challenge_type'] as String? ?? 'SAVINGS_TARGET',
      suggestedTargetAmount:
          json['suggested_target_amount'] as String? ?? '0.00',
      suggestedDays: json['suggested_days'] as int? ?? 30,
      category: json['category'] as String?,
    );
  }
}

class ChallengeModel {
  final String id;
  final String title;
  final String? description;
  final String challengeType;
  final String targetAmount;
  final String currentValue;
  final String remainingValue;
  final String progressPct;
  final String startDate;
  final String endDate;
  final int daysRemaining;
  final String status;

  const ChallengeModel({
    required this.id,
    required this.title,
    this.description,
    required this.challengeType,
    required this.targetAmount,
    required this.currentValue,
    required this.remainingValue,
    required this.progressPct,
    required this.startDate,
    required this.endDate,
    required this.daysRemaining,
    required this.status,
  });

  factory ChallengeModel.fromJson(Map<String, dynamic> json) {
    return ChallengeModel(
      id: json['id'] as String? ?? '',
      title: json['title'] as String? ?? '',
      description: json['description'] as String?,
      challengeType: json['challenge_type'] as String? ?? 'SAVINGS_TARGET',
      targetAmount: json['target_amount'] as String? ?? '0.00',
      currentValue: json['current_value'] as String? ?? '0.00',
      remainingValue: json['remaining_value'] as String? ?? '0.00',
      progressPct: json['progress_pct'] as String? ?? '0.00',
      startDate: json['start_date'] as String? ?? '',
      endDate: json['end_date'] as String? ?? '',
      daysRemaining: json['days_remaining'] as int? ?? 0,
      status: json['status'] as String? ?? 'ACTIVE',
    );
  }
}

class StreakModel {
  final String id;
  final String name;
  final String cadence;
  final String minAmount;
  final String startDate;
  final String status;
  final int currentStreak;
  final int longestStreak;
  final String currentPeriodAmount;
  final String currentPeriodRemaining;
  final String nextDeadline;

  const StreakModel({
    required this.id,
    required this.name,
    required this.cadence,
    required this.minAmount,
    required this.startDate,
    required this.status,
    required this.currentStreak,
    required this.longestStreak,
    required this.currentPeriodAmount,
    required this.currentPeriodRemaining,
    required this.nextDeadline,
  });

  factory StreakModel.fromJson(Map<String, dynamic> json) {
    return StreakModel(
      id: json['id'] as String? ?? '',
      name: json['name'] as String? ?? '',
      cadence: json['cadence'] as String? ?? 'WEEKLY',
      minAmount: json['min_amount'] as String? ?? '0.00',
      startDate: json['start_date'] as String? ?? '',
      status: json['status'] as String? ?? 'ACTIVE',
      currentStreak: json['current_streak'] as int? ?? 0,
      longestStreak: json['longest_streak'] as int? ?? 0,
      currentPeriodAmount: json['current_period_amount'] as String? ?? '0.00',
      currentPeriodRemaining:
          json['current_period_remaining'] as String? ?? '0.00',
      nextDeadline: json['next_deadline'] as String? ?? '',
    );
  }
}

class HealthDimensionScoreModel {
  final String key;
  final String name;
  final int baseWeightPct;
  final int effectiveWeightPct;
  final int? score;
  final bool available;
  final String reason;
  final String? suggestion;

  const HealthDimensionScoreModel({
    required this.key,
    required this.name,
    required this.baseWeightPct,
    required this.effectiveWeightPct,
    this.score,
    required this.available,
    required this.reason,
    this.suggestion,
  });

  factory HealthDimensionScoreModel.fromJson(Map<String, dynamic> json) {
    return HealthDimensionScoreModel(
      key: json['key'] as String? ?? '',
      name: json['name'] as String? ?? '',
      baseWeightPct: json['base_weight_pct'] as int? ?? 0,
      effectiveWeightPct: json['effective_weight_pct'] as int? ?? 0,
      score: json['score'] as int?,
      available: json['available'] as bool? ?? false,
      reason: json['reason'] as String? ?? '',
      suggestion: json['suggestion'] as String?,
    );
  }
}

class HealthScoreModel {
  final String periodLabel;
  final String formulaVersion;
  final int overallScore;
  final String band;
  final bool isProvisional;
  final String confidenceLevel;
  final int dataCoveragePct;
  final List<HealthDimensionScoreModel> dimensions;
  final List<String> recommendations;
  final String disclaimer;

  const HealthScoreModel({
    required this.periodLabel,
    required this.formulaVersion,
    required this.overallScore,
    required this.band,
    required this.isProvisional,
    required this.confidenceLevel,
    required this.dataCoveragePct,
    required this.dimensions,
    required this.recommendations,
    required this.disclaimer,
  });

  factory HealthScoreModel.fromJson(Map<String, dynamic> json) {
    return HealthScoreModel(
      periodLabel: json['period_label'] as String? ?? '',
      formulaVersion: json['formula_version'] as String? ?? 'v1.0',
      overallScore: json['overall_score'] as int? ?? 0,
      band: json['band'] as String? ?? 'Insufficient Data',
      isProvisional: json['is_provisional'] as bool? ?? true,
      confidenceLevel: json['confidence_level'] as String? ?? 'INSUFFICIENT',
      dataCoveragePct: json['data_coverage_pct'] as int? ?? 0,
      dimensions: (json['dimensions'] as List<dynamic>? ?? [])
          .map((e) =>
              HealthDimensionScoreModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      recommendations: (json['recommendations'] as List<dynamic>? ?? [])
          .map((e) => e.toString())
          .toList(),
      disclaimer: json['disclaimer'] as String? ?? '',
    );
  }
}

class SimulationModel {
  final String? id;
  final String name;
  final String scenarioType;
  final int durationMonths;
  final String baselineAvailableBalance;
  final String projectedFinalBalance;
  final String projectedTotalSavings;
  final int? monthsToTarget;
  final String calculationVersion;

  const SimulationModel({
    this.id,
    required this.name,
    required this.scenarioType,
    required this.durationMonths,
    required this.baselineAvailableBalance,
    required this.projectedFinalBalance,
    required this.projectedTotalSavings,
    this.monthsToTarget,
    required this.calculationVersion,
  });

  factory SimulationModel.fromJson(Map<String, dynamic> json) {
    return SimulationModel(
      id: json['id'] as String?,
      name: json['name'] as String? ?? '',
      scenarioType: json['scenario_type'] as String? ?? 'SAVINGS_PROJECTION',
      durationMonths: json['duration_months'] as int? ?? 12,
      baselineAvailableBalance:
          json['baseline_available_balance'] as String? ?? '0.00',
      projectedFinalBalance:
          json['projected_final_balance'] as String? ?? '0.00',
      projectedTotalSavings:
          json['projected_total_savings'] as String? ?? '0.00',
      monthsToTarget: json['months_to_target'] as int?,
      calculationVersion: json['calculation_version'] as String? ?? 'sim-v1.0',
    );
  }
}

class EmergencyFundActivityModel {
  final String id;
  final String activityType;
  final String amount;
  final String? reason;
  final String activityDate;
  final bool isReversed;

  const EmergencyFundActivityModel({
    required this.id,
    required this.activityType,
    required this.amount,
    this.reason,
    required this.activityDate,
    required this.isReversed,
  });

  factory EmergencyFundActivityModel.fromJson(Map<String, dynamic> json) {
    return EmergencyFundActivityModel(
      id: json['id'] as String? ?? '',
      activityType: json['activity_type'] as String? ?? 'CONTRIBUTION',
      amount: json['amount'] as String? ?? '0.00',
      reason: json['reason'] as String?,
      activityDate: json['activity_date'] as String? ?? '',
      isReversed: json['is_reversed'] as bool? ?? false,
    );
  }
}

class EmergencyFundModel {
  final bool isConfigured;
  final String name;
  final int targetCoverageMonths;
  final String monthlyEssentialExpenses;
  final String targetAmount;
  final String currentBalance;
  final String remainingAmount;
  final String progressPct;
  final String? coverageMonths;
  final String recommendation;
  final List<EmergencyFundActivityModel> recentActivities;

  const EmergencyFundModel({
    required this.isConfigured,
    required this.name,
    required this.targetCoverageMonths,
    required this.monthlyEssentialExpenses,
    required this.targetAmount,
    required this.currentBalance,
    required this.remainingAmount,
    required this.progressPct,
    this.coverageMonths,
    required this.recommendation,
    required this.recentActivities,
  });

  factory EmergencyFundModel.fromJson(Map<String, dynamic> json) {
    return EmergencyFundModel(
      isConfigured: json['is_configured'] as bool? ?? false,
      name: json['name'] as String? ?? 'Emergency Fund',
      targetCoverageMonths: json['target_coverage_months'] as int? ?? 6,
      monthlyEssentialExpenses:
          json['monthly_essential_expenses'] as String? ?? '0.00',
      targetAmount: json['target_amount'] as String? ?? '0.00',
      currentBalance: json['current_balance'] as String? ?? '0.00',
      remainingAmount: json['remaining_amount'] as String? ?? '0.00',
      progressPct: json['progress_pct'] as String? ?? '0.00',
      coverageMonths: json['coverage_months'] as String?,
      recommendation: json['recommendation'] as String? ?? '',
      recentActivities: (json['recent_activities'] as List<dynamic>? ?? [])
          .map((e) =>
              EmergencyFundActivityModel.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class JournalEntryModel {
  final String id;
  final String title;
  final String body;
  final String entryType;
  final String entryDate;
  final List<String> tags;
  final String? mood;
  final bool isArchived;

  const JournalEntryModel({
    required this.id,
    required this.title,
    required this.body,
    required this.entryType,
    required this.entryDate,
    required this.tags,
    this.mood,
    required this.isArchived,
  });

  factory JournalEntryModel.fromJson(Map<String, dynamic> json) {
    return JournalEntryModel(
      id: json['id'] as String? ?? '',
      title: json['title'] as String? ?? '',
      body: json['body'] as String? ?? '',
      entryType: json['entry_type'] as String? ?? 'FREE_FORM',
      entryDate: json['entry_date'] as String? ?? '',
      tags: (json['tags'] as List<dynamic>? ?? [])
          .map((e) => e.toString())
          .toList(),
      mood: json['mood'] as String?,
      isArchived: json['is_archived'] as bool? ?? false,
    );
  }
}
