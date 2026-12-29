import 'package:decimal/decimal.dart';

/// INR-safe monetary and date formatting helpers for Orna.
class OrnaFormatter {
  OrnaFormatter._();

  /// Formats a numeric string in Indian numbering system (e.g. ₹1,25,000.00).
  static String formatInr(String? rawAmount, {bool showDecimals = true}) {
    if (rawAmount == null || rawAmount.trim().isEmpty) return '—';
    final parsed = Decimal.tryParse(rawAmount.trim());
    if (parsed == null) return rawAmount;
    final doubleVal = parsed.toDouble();
    final isNeg = doubleVal < 0;
    final fixed = doubleVal.abs().toStringAsFixed(showDecimals ? 2 : 0);
    final parts = fixed.split('.');
    final grouped = _groupIndianDigits(parts[0]);
    final dec = parts.length > 1 ? '.${parts[1]}' : '';
    return '${isNeg ? '-' : ''}₹$grouped$dec';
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

  /// Validates and normalizes a non-negative monetary input to 2 decimal places.
  /// Returns null if input is empty; throws [FormatException] if invalid or negative.
  static String? normalizeMonetaryInput(String? raw) {
    if (raw == null || raw.trim().isEmpty) return null;
    final cleaned = raw.trim().replaceAll(',', '');
    final parsed = Decimal.tryParse(cleaned);
    if (parsed == null || parsed < Decimal.zero) {
      throw const FormatException('Enter a valid non-negative amount.');
    }
    return parsed.toDouble().toStringAsFixed(2);
  }

  static String formatIsoDate(String? isoDate) {
    if (isoDate == null || isoDate.trim().isEmpty) return '—';
    final parsed = DateTime.tryParse(isoDate.trim());
    if (parsed == null) return isoDate;
    const months = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'May',
      'Jun',
      'Jul',
      'Aug',
      'Sep',
      'Oct',
      'Nov',
      'Dec',
    ];
    return '${parsed.day} ${months[parsed.month - 1]} ${parsed.year}';
  }
}