import 'dart:convert';
import 'dart:io';

/// Saves UTF-8 CSV content to a file in the system temp/downloads directory
/// and returns the saved file path.
Future<String?> saveCsvFile(String filename, String csvContent) async {
  final dir = Directory.systemTemp;
  final file = File('${dir.path}/$filename');
  await file.writeAsBytes(utf8.encode(csvContent), flush: true);
  return file.path;
}

