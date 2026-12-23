import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

export 'package:mocktail/mocktail.dart';
export '../test_helpers.dart';

/// Pumps [child] wrapped in a clean [MaterialApp] for widget testing.
///
/// Sets empty mock [SharedPreferences] values by default so widgets that
/// read theme or preference keys do not throw [MissingPluginException].
Future<void> pumpTestWidget(
  WidgetTester tester,
  Widget child, {
  ThemeData? theme,
  Map<String, Object> initialPrefs = const {},
}) async {
  SharedPreferences.setMockInitialValues(initialPrefs);
  await tester.pumpWidget(
    MaterialApp(
      theme: theme,
      home: child,
    ),
  );
}

