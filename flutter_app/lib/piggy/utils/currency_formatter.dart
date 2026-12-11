/// Indian (en-IN) INR currency and date formatting utilities for Piggy.
class PiggyFormatter {
  PiggyFormatter._();

  /// Formats an amount using Indian number grouping (e.g., ₹1,00,000.00, -₹5,000.00).
  static String formatInr(
    String rawAmount, {
    bool showDecimals = true,
    bool showPlusSign = false,
  }) {
    final parsed = double.tryParse(rawAmount.trim()) ?? 0.0;
    return formatInrDouble(
      parsed,
      showDecimals: showDecimals,
      showPlusSign: showPlusSign,
    );
  }

  static String formatInrDouble(
    double value, {
    bool showDecimals = true,
    bool showPlusSign = false,
  }) {
    final isNeg = value < 0;
    final absVal = value.abs();
    final fixed = absVal.toStringAsFixed(showDecimals ? 2 : 0);
    final parts = fixed.split('.');
    final intPart = parts[0];
    final decPart = parts.length > 1 ? '.${parts[1]}' : '';

    final grouped = _groupIndianDigits(intPart);
    final sign = isNeg ? '-' : (showPlusSign && absVal > 0 ? '+' : '');
    return '$sign₹$grouped$decPart';
  }

  /// Compact Indian currency formatting for chart axes (e.g., ₹1.5L, ₹25K, ₹800).
  static String formatCompactInr(double value) {
    final isNeg = value < 0;
    final absVal = value.abs();
    final sign = isNeg ? '-' : '';
    if (absVal >= 10000000) {
      return '$sign₹${(absVal / 10000000).toStringAsFixed(1)}Cr';
    }
    if (absVal >= 100000) {
      return '$sign₹${(absVal / 100000).toStringAsFixed(1)}L';
    }
    if (absVal >= 1000) {
      return '$sign₹${(absVal / 1000).toStringAsFixed(absVal >= 10000 ? 0 : 1)}K';
    }
    return '$sign₹${absVal.toStringAsFixed(0)}';
  }

  static String _groupIndianDigits(String digits) {
    if (digits.length <= 3) return digits;
    final lastThree = digits.substring(digits.length - 3);
    var remaining = digits.substring(0, digits.length - 3);
    final groups = <String>[];
    while (remaining.length > 2) {
      groups.insert(0, remaining.substring(remaining.length - 2));
      remaining = remaining.substring(0, remaining.length - 2);
    }
    if (remaining.isNotEmpty) {
      groups.insert(0, remaining);
    }
    return '${groups.join(',')},$lastThree';
  }

  static String formatPercentage(String rawPct) {
    final val = double.tryParse(rawPct.trim()) ?? 0.0;
    return '${val.toStringAsFixed(val % 1 == 0 ? 0 : 1)}%';
  }

  static String formatIsoDate(String isoDate) {
    final parsed = DateTime.tryParse(isoDate);
    if (parsed == null) return isoDate;
    const months = [
      'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
    ];
    return '${parsed.day} ${months[parsed.month - 1]} ${parsed.year}';
  }

  static String formatFullDate(DateTime dt) {
    const weekdays = [
      'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday',
    ];
    const months = [
      'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
    ];
    return '${weekdays[dt.weekday - 1]}, ${dt.day} ${months[dt.month - 1]} ${dt.year}';
  }

  static String greetingForHour(int hour) {
    if (hour < 12) return 'Good morning';
    if (hour < 17) return 'Good afternoon';
    return 'Good evening';
  }
}

