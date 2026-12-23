import 'package:decimal/decimal.dart';

/// Deterministic, Decimal-safe financial calculations mirroring
/// `backend/app/modules/piggy/domain/calculations.py`.
class PiggyLocalCalculations {
  PiggyLocalCalculations._();

  static final Decimal zero = Decimal.zero;
  static final Decimal hundred = Decimal.fromInt(100);

  static Decimal toDecimal(Object? value, [Decimal? fallback]) {
    if (value == null) return fallback ?? zero;
    if (value is Decimal) return value;
    final parsed = Decimal.tryParse(value.toString().trim());
    return parsed ?? (fallback ?? zero);
  }

  static String formatDecimal2(Decimal value) {
    final rounded = value.round(scale: 2);
    return rounded.toStringAsFixed(2);
  }

  /// Simulated, reversed, or deleted transactions must never affect calculations.
  static bool isEffectiveTransaction(Map<String, Object?> tx) {
    if ((tx['is_deleted'] as int? ?? 0) != 0) return false;
    if ((tx['is_reversed'] as int? ?? 0) != 0) return false;
    if ((tx['is_simulated'] as int? ?? 0) != 0) return false;
    return true;
  }

  static Decimal calculateNetSavings(Decimal totalIncome, Decimal totalExpenses) {
    return (totalIncome - totalExpenses).round(scale: 2);
  }

  static Decimal calculateSavingsRate(Decimal totalIncome, Decimal netSavings) {
    if (totalIncome <= zero) return zero;
    final ratio = (netSavings * hundred) / totalIncome;
    return ratio.toDecimal(scaleOnInfinitePrecision: 4).round(scale: 2);
  }

  /// Calculates `available_balance`, `emergency_fund_balance`,
  /// `total_income_all_time`, `total_expense_all_time`, and per-account balances.
  static BalanceCalculationResult calculateBalances({
    required Iterable<Map<String, Object?>> accounts,
    required Iterable<Map<String, Object?>> transactions,
    Set<String> jarIds = const {},
  }) {
    final emergencyIds = <String>{};
    final accountBalances = <String, Decimal>{};
    var available = zero;
    var emergency = zero;

    for (final acc in accounts) {
      if ((acc['is_active'] as int? ?? 1) == 0) continue;
      final id = acc['id'] as String;
      final opening = toDecimal(acc['opening_balance']);
      accountBalances[id] = opening;

      final isEmergency =
          (acc['is_emergency_fund'] as int? ?? 0) != 0 ||
          (acc['account_type'] as String? ?? '') == 'EMERGENCY_FUND';
      if (isEmergency) {
        emergencyIds.add(id);
        emergency += opening;
      } else {
        available += opening;
      }
    }

    var totalIncomeAllTime = zero;
    var totalExpenseAllTime = zero;

    for (final tx in transactions) {
      if (!isEffectiveTransaction(tx)) continue;

      var amt = toDecimal(tx['amount']);
      if (amt < zero) amt = -amt;

      final txType = (tx['transaction_type'] as String? ?? '').toUpperCase();
      final srcAcc = tx['account_id'] as String?;
      final dstAcc = tx['target_account_id'] as String?;

      if (txType == 'INCOME') {
        totalIncomeAllTime += amt;
        if (srcAcc != null && accountBalances.containsKey(srcAcc)) {
          accountBalances[srcAcc] = accountBalances[srcAcc]! + amt;
        }
        if (srcAcc != null && emergencyIds.contains(srcAcc)) {
          emergency += amt;
        } else {
          available += amt;
        }
      } else if (txType == 'EXPENSE') {
        totalExpenseAllTime += amt;
        if (srcAcc != null && accountBalances.containsKey(srcAcc)) {
          accountBalances[srcAcc] = accountBalances[srcAcc]! - amt;
        }
        if (srcAcc != null && emergencyIds.contains(srcAcc)) {
          emergency -= amt;
        } else if (srcAcc != null && jarIds.contains(srcAcc)) {
          // Jar-funded expense: already deducted from available_balance at contribution time.
        } else {
          available -= amt;
        }
      } else if (txType == 'SAVINGS_ALLOCATION') {
        if (dstAcc == '__AVAILABLE__') {
          if (srcAcc == null || !emergencyIds.contains(srcAcc)) {
            available += amt;
          }
        } else if (dstAcc != null && emergencyIds.contains(dstAcc)) {
          if (srcAcc == null || !emergencyIds.contains(srcAcc)) {
            available -= amt;
            emergency += amt;
          }
        } else if (srcAcc == null || !emergencyIds.contains(srcAcc)) {
          available -= amt;
        }
      } else if (txType == 'INTERNAL_TRANSFER') {
        if (srcAcc != null && accountBalances.containsKey(srcAcc)) {
          accountBalances[srcAcc] = accountBalances[srcAcc]! - amt;
        }
        if (dstAcc != null && accountBalances.containsKey(dstAcc)) {
          accountBalances[dstAcc] = accountBalances[dstAcc]! + amt;
        }
        final srcIsEmg = srcAcc != null && emergencyIds.contains(srcAcc);
        final dstIsEmg = dstAcc != null && emergencyIds.contains(dstAcc);
        if (!srcIsEmg && dstIsEmg) {
          available -= amt;
          emergency += amt;
        } else if (srcIsEmg && !dstIsEmg) {
          emergency -= amt;
          available += amt;
        }
      }
    }

    return BalanceCalculationResult(
      availableBalance: available.round(scale: 2),
      emergencyFundBalance: emergency.round(scale: 2),
      totalIncomeAllTime: totalIncomeAllTime.round(scale: 2),
      totalExpenseAllTime: totalExpenseAllTime.round(scale: 2),
      accountBalances: accountBalances.map((k, v) => MapEntry(k, v.round(scale: 2))),
    );
  }

  /// Summarizes effective INCOME and EXPENSE within [startDate, endDate] inclusive.
  static PeriodSummaryResult summarizePeriodTransactions({
    required Iterable<Map<String, Object?>> transactions,
    required String startDate,
    required String endDate,
  }) {
    var income = zero;
    var expenses = zero;
    final categoryExpenses = <String, Decimal>{};

    for (final tx in transactions) {
      if (!isEffectiveTransaction(tx)) continue;
      final txDate = tx['transaction_date'] as String? ?? '';
      if (txDate.compareTo(startDate) < 0 || txDate.compareTo(endDate) > 0) {
        continue;
      }

      final txType = (tx['transaction_type'] as String? ?? '').toUpperCase();
      var amt = toDecimal(tx['amount']);
      if (amt < zero) amt = -amt;

      if (txType == 'INCOME') {
        income += amt;
      } else if (txType == 'EXPENSE') {
        expenses += amt;
        final cat = (tx['category'] as String?)?.isNotEmpty == true
            ? tx['category'] as String
            : 'Other';
        categoryExpenses[cat] = (categoryExpenses[cat] ?? zero) + amt;
      }
    }

    final net = calculateNetSavings(income, expenses);
    final rate = calculateSavingsRate(income, net);

    final sortedCategories = categoryExpenses.entries.toList()
      ..sort((a, b) => b.value.compareTo(a.value));

    return PeriodSummaryResult(
      income: income.round(scale: 2),
      expenses: expenses.round(scale: 2),
      netSavings: net,
      savingsRate: rate,
      categoryExpenses: {
        for (final e in sortedCategories) e.key: e.value.round(scale: 2),
      },
    );
  }
}

class BalanceCalculationResult {
  final Decimal availableBalance;
  final Decimal emergencyFundBalance;
  final Decimal totalIncomeAllTime;
  final Decimal totalExpenseAllTime;
  final Map<String, Decimal> accountBalances;

  const BalanceCalculationResult({
    required this.availableBalance,
    required this.emergencyFundBalance,
    required this.totalIncomeAllTime,
    required this.totalExpenseAllTime,
    required this.accountBalances,
  });
}

class PeriodSummaryResult {
  final Decimal income;
  final Decimal expenses;
  final Decimal netSavings;
  final Decimal savingsRate;
  final Map<String, Decimal> categoryExpenses;

  const PeriodSummaryResult({
    required this.income,
    required this.expenses,
    required this.netSavings,
    required this.savingsRate,
    required this.categoryExpenses,
  });
}

