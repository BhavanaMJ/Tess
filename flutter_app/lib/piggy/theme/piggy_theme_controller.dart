import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Manages Piggy theme preference (System, Light, Dark) independently of TESS.
class PiggyThemeController extends ChangeNotifier {
  static final PiggyThemeController instance = PiggyThemeController._();
  PiggyThemeController._();

  static const String themePrefKey = 'piggy_theme_mode';
  ThemeMode _themeMode = ThemeMode.system;
  bool _initialized = false;

  ThemeMode get themeMode => _themeMode;

  Future<void> init() async {
    if (_initialized) return;
    try {
      final prefs = await SharedPreferences.getInstance();
      final saved = prefs.getString(themePrefKey);
      switch (saved) {
        case 'light':
          _themeMode = ThemeMode.light;
          break;
        case 'dark':
          _themeMode = ThemeMode.dark;
          break;
        case 'system':
        default:
          _themeMode = ThemeMode.system;
          break;
      }
    } catch (_) {
      _themeMode = ThemeMode.system;
    } finally {
      _initialized = true;
      notifyListeners();
    }
  }

  Future<void> setThemeMode(ThemeMode mode) async {
    if (_themeMode == mode) return;
    _themeMode = mode;
    notifyListeners();
    try {
      final prefs = await SharedPreferences.getInstance();
      final val = switch (mode) {
        ThemeMode.light => 'light',
        ThemeMode.dark => 'dark',
        ThemeMode.system => 'system',
      };
      await prefs.setString(themePrefKey, val);
    } catch (_) {
      // Non-fatal persistence failure
    }
  }
}

