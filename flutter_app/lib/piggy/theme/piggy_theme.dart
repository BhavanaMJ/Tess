import 'package:flutter/material.dart';
import 'piggy_colors.dart';
import 'piggy_spacing.dart';
import 'piggy_typography.dart';

/// Piggy Pastel Material Theme (Light & Dark).
class PiggyTheme {
  PiggyTheme._();

  static ThemeData get lightTheme {
    final colorScheme = ColorScheme.fromSeed(
      seedColor: PiggyColors.coralPink,
      brightness: Brightness.light,
      primary: PiggyColors.coralPink,
      onPrimary: Colors.white,
      secondary: PiggyColors.blushPink,
      onSecondary: PiggyColors.primaryText,
      surface: PiggyColors.surfaceLight,
      onSurface: PiggyColors.primaryText,
      error: PiggyColors.expenses,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      fontFamily: PiggyTypography.uiFont,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: PiggyColors.warmCream,
      cardColor: PiggyColors.surfaceLight,
      dividerColor: PiggyColors.border,
      appBarTheme: const AppBarTheme(
        backgroundColor: PiggyColors.warmCream,
        foregroundColor: PiggyColors.primaryText,
        elevation: 0,
        scrolledUnderElevation: 0,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: PiggyColors.surfaceLight,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(PiggyRadius.md),
          borderSide: const BorderSide(color: PiggyColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(PiggyRadius.md),
          borderSide: const BorderSide(color: PiggyColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(PiggyRadius.md),
          borderSide: const BorderSide(color: PiggyColors.coralPink, width: 1.5),
        ),
      ),
    );
  }

  static ThemeData get darkTheme {
    final colorScheme = ColorScheme.fromSeed(
      seedColor: PiggyColors.coralPink,
      brightness: Brightness.dark,
      primary: PiggyColors.coralPink,
      onPrimary: PiggyColors.bgDark,
      secondary: PiggyColors.blushPink,
      onSecondary: PiggyColors.bgDark,
      surface: PiggyColors.surfaceDark,
      onSurface: PiggyColors.primaryTextDark,
      error: PiggyColors.expenses,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      fontFamily: PiggyTypography.uiFont,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: PiggyColors.bgDark,
      cardColor: PiggyColors.cardDark,
      dividerColor: PiggyColors.borderDark,
      appBarTheme: const AppBarTheme(
        backgroundColor: PiggyColors.bgDark,
        foregroundColor: PiggyColors.primaryTextDark,
        elevation: 0,
        scrolledUnderElevation: 0,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: PiggyColors.surfaceDark,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(PiggyRadius.md),
          borderSide: const BorderSide(color: PiggyColors.borderDark),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(PiggyRadius.md),
          borderSide: const BorderSide(color: PiggyColors.borderDark),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(PiggyRadius.md),
          borderSide: const BorderSide(color: PiggyColors.coralPink, width: 1.5),
        ),
      ),
    );
  }
}

