import 'package:flutter/material.dart';
import 'orna_colors.dart';

/// Material 3 theme definitions for the standalone Orna application.
class OrnaTheme {
  OrnaTheme._();

  static ThemeData get lightTheme {
    const colorScheme = ColorScheme.light(
      primary: OrnaColors.warmGold,
      onPrimary: Colors.white,
      secondary: OrnaColors.emeraldAccent,
      onSecondary: Colors.white,
      surface: OrnaColors.ivorySurface,
      onSurface: OrnaColors.deepCharcoal,
      error: OrnaColors.rubyError,
      onError: Colors.white,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: OrnaColors.champagne,
      appBarTheme: const AppBarTheme(
        backgroundColor: OrnaColors.champagne,
        foregroundColor: OrnaColors.deepCharcoal,
        elevation: 0,
        scrolledUnderElevation: 0,
      ),
      cardTheme: CardThemeData(
        color: OrnaColors.ivorySurface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: OrnaColors.borderSubtle),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: OrnaColors.ivorySurface,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: OrnaColors.borderSubtle),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: OrnaColors.borderSubtle),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: OrnaColors.warmGold, width: 1.5),
        ),
      ),
    );
  }

  static ThemeData get darkTheme {
    const colorScheme = ColorScheme.dark(
      primary: OrnaColors.softGold,
      onPrimary: OrnaColors.deepCharcoal,
      secondary: OrnaColors.emeraldAccent,
      onSecondary: Colors.white,
      surface: OrnaColors.darkSurface,
      onSurface: Colors.white,
      error: OrnaColors.rubyError,
      onError: Colors.white,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: OrnaColors.darkBackground,
      appBarTheme: const AppBarTheme(
        backgroundColor: OrnaColors.darkBackground,
        foregroundColor: Colors.white,
        elevation: 0,
        scrolledUnderElevation: 0,
      ),
      cardTheme: CardThemeData(
        color: OrnaColors.darkSurface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: OrnaColors.darkBorder),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: OrnaColors.darkSurface,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: OrnaColors.darkBorder),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: OrnaColors.darkBorder),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: OrnaColors.softGold, width: 1.5),
        ),
      ),
    );
  }
}

