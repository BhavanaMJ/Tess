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

