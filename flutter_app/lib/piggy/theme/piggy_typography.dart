import 'package:flutter/material.dart';

/// Piggy Typography Tokens.
/// Uses Inter for UI copy and JetBrains Mono with tabular numerals for monetary amounts.
class PiggyTypography {
  PiggyTypography._();

  static const String uiFont = 'Inter';
  static const String monoFont = 'JetBrains Mono';

  static TextStyle displayAmount(Color color, {double fontSize = 30}) {
    return TextStyle(
      fontFamily: monoFont,
      fontSize: fontSize,
      fontWeight: FontWeight.w700,
      color: color,
      letterSpacing: -0.5,
      fontFeatures: const [FontFeature.tabularFigures()],
    );
  }

  static TextStyle monoAmount(Color color, {double fontSize = 16, FontWeight weight = FontWeight.w600}) {
    return TextStyle(
      fontFamily: monoFont,
      fontSize: fontSize,
      fontWeight: weight,
      color: color,
      fontFeatures: const [FontFeature.tabularFigures()],
    );
  }

  static TextStyle heading(Color color, {double fontSize = 20}) {
    return TextStyle(
      fontFamily: uiFont,
      fontSize: fontSize,
      fontWeight: FontWeight.w700,
      color: color,
      letterSpacing: -0.3,
    );
  }

  static TextStyle title(Color color, {double fontSize = 15}) {
    return TextStyle(
      fontFamily: uiFont,
      fontSize: fontSize,
      fontWeight: FontWeight.w600,
      color: color,
    );
  }

  static TextStyle body(Color color, {double fontSize = 13, FontWeight weight = FontWeight.w400}) {
    return TextStyle(
      fontFamily: uiFont,
      fontSize: fontSize,
      fontWeight: weight,
      color: color,
    );
  }

  static TextStyle caption(Color color, {double fontSize = 11}) {
    return TextStyle(
      fontFamily: uiFont,
      fontSize: fontSize,
      fontWeight: FontWeight.w500,
      color: color,
    );
  }
}

