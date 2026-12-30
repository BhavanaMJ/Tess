import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

/// Manages persistent local garment image files inside app-private storage (`WRD-02`).
///
/// Copies picked/captured images out of ephemeral OS temp directories into
/// `<appDocsDir>/attire_images/` so image references remain valid across restarts.
class AttireImageStorage {
  static const String imagesFolderName = 'attire_images';

  final Future<Directory> Function()? _baseDirProvider;

  const AttireImageStorage({
    Future<Directory> Function()? baseDirProvider,
  }) : _baseDirProvider = baseDirProvider;

  /// Returns true if [ref] points to a local filesystem path rather than a remote URL.
  static bool isLocalFileRef(String? ref) {
    if (ref == null || ref.trim().isEmpty) return false;
    final trimmed = ref.trim();
    if (trimmed.startsWith('http://') ||
        trimmed.startsWith('https://') ||
        trimmed.startsWith('/api/')) {
      return false;
    }
    if (trimmed.startsWith('file://')) return true;
    // Windows drive path or POSIX absolute path (non-/api/...)
    return trimmed.startsWith('/') ||
        RegExp(r'^[A-Za-z]:[/\\]').hasMatch(trimmed);
  }

  /// Extracts a clean filesystem path from [ref] (stripping `file://` if present).
  static String normalizeLocalPath(String ref) {
    final trimmed = ref.trim();
    if (trimmed.startsWith('file://')) {
      return Uri.parse(trimmed).toFilePath();
    }
    return trimmed;
  }

  Future<Directory> resolveImagesDirectory() async {
    final base = _baseDirProvider != null
        ? await _baseDirProvider!()
        : await getApplicationDocumentsDirectory();
    final dir = Directory(p.join(base.path, imagesFolderName));
    if (!await dir.exists()) {
      await dir.create(recursive: true);
    }
    return dir;
  }

  /// Persists [sourcePath] into app-private storage under [garmentId].
  /// Returns the new persistent file path.
  Future<String> persistPickedImage(
    String sourcePath, {
    required String garmentId,
  }) async {
    if (kIsWeb) return sourcePath;
    final sourceFile = File(normalizeLocalPath(sourcePath));
    if (!await sourceFile.exists()) {
      throw FileSystemException('Selected image file not found', sourcePath);
    }

    final dir = await resolveImagesDirectory();
    final ext = p.extension(sourcePath).isNotEmpty
        ? p.extension(sourcePath).toLowerCase()
        : '.jpg';
    final safeId = garmentId.replaceAll(RegExp(r'[^A-Za-z0-9_-]'), '_');
    final stamp = DateTime.now().millisecondsSinceEpoch;
    final targetPath = p.join(dir.path, '${safeId}_$stamp$ext');

    await sourceFile.copy(targetPath);
    return targetPath;
  }

  /// Deletes [imageRef] only if it is a managed local file inside `attire_images/`.
  Future<bool> deleteManagedImageIfExists(String? imageRef) async {
    if (kIsWeb || !isLocalFileRef(imageRef)) return false;
    final normalized = normalizeLocalPath(imageRef!);
    final dir = await resolveImagesDirectory();
    final canonicalDir = p.canonicalize(dir.path);
    final canonicalTarget = p.canonicalize(normalized);
    if (!canonicalTarget.startsWith('$canonicalDir${p.separator}')) {
      return false;
    }
    final file = File(canonicalTarget);
    if (await file.exists()) {
      await file.delete();
      return true;
    }
    return false;
  }
}
