import 'package:flutter/material.dart';

/// Piggy Pastel Design System — Centralized Color Tokens.
/// Follows Piggy Product, Brand & Development Specification v1.0.
class PiggyColors {
  PiggyColors._();

  // Brand Primary Palette
  static const Color blushPink = Color(0xFFF4A6B7);
  static const Color coralPink = Color(0xFFED8298);
  static const Color softPeach = Color(0xFFFFD6C2);
  static const Color warmCream = Color(0xFFFFF8F0);
  static const Color lavender = Color(0xFFDCD2F5);
  static const Color butterYellow = Color(0xFFFFE7A3);

  // Semantic Colors
  static const Color income = Color(0xFF269B78);
  static const Color expenses = Color(0xFFD96570);
  static const Color warning = Color(0xFFD99532);
  static const Color information = Color(0xFF5689C7);

  // Light Mode Neutrals
  static const Color primaryText = Color(0xFF29252A);
  static const Color secondaryText = Color(0xFF82777C);
  static const Color border = Color(0xFFEDE4E1);
  static const Color surfaceLight = Color(0xFFFFFFFF);
  static const Color cardTintLight = Color(0xFFFFFCF8);

  // Dark Mode Neutrals (harmonized with warm plum/charcoal for accessible contrast)
  static const Color bgDark = Color(0xFF19161A);
  static const Color surfaceDark = Color(0xFF241F26);
  static const Color cardDark = Color(0xFF2C262E);
  static const Color primaryTextDark = Color(0xFFF9F4F2);
  static const Color secondaryTextDark = Color(0xFFB8AEB3);
  static const Color borderDark = Color(0xFF3E3640);

  // Context-aware helpers
  static Color backgroundOf(BuildContext context) =>
      Theme.of(context).brightness == Brightness.dark ? bgDark : warmCream;

  static Color surfaceOf(BuildContext context) =>
      Theme.of(context).brightness == Brightness.dark ? surfaceDark : surfaceLight;

  static Color cardOf(BuildContext context) =>
      Theme.of(context).brightness == Brightness.dark ? cardDark : surfaceLight;

  static Color primaryTextOf(BuildContext context) =>
      Theme.of(context).brightness == Brightness.dark ? primaryTextDark : primaryText;

  static Color secondaryTextOf(BuildContext context) =>
      Theme.of(context).brightness == Brightness.dark ? secondaryTextDark : secondaryText;

  static Color borderOf(BuildContext context) =>
      Theme.of(context).brightness == Brightness.dark ? borderDark : border;
}

