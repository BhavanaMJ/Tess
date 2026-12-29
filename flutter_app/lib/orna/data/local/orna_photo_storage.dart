import 'dart:io';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

/// Module-owned local image storage under the `orna` namespace.
///
/// Copies picked photos into app-private `orna/photos/` storage and never
/// stores large binary blobs directly inside SQLite.
class OrnaPhotoStorage {
  final Future<Directory> Function()? _baseDirProvider;

  OrnaPhotoStorage({Future<Directory> Function()? baseDirProvider})
      : _baseDirProvider = baseDirProvider;

  Future<Directory> _resolvePhotoDir() async {
    final provider = _baseDirProvider;
    final root = provider != null
        ? await provider()
        : await getApplicationDocumentsDirectory();
    final photoDir = Directory(p.join(root.path, 'orna', 'photos'));
    if (!await photoDir.exists()) {
      await photoDir.create(recursive: true);
    }
    return photoDir;
  }

  /// Copies [sourcePath] into Orna's dedicated `orna/photos/` directory.
  /// Throws [FileSystemException] if the source file does not exist.
  Future<String> savePhotoFile(String sourcePath,
      {required String photoId}) async {
    final sourceFile = File(sourcePath);
    if (!await sourceFile.exists()) {
      throw FileSystemException('Selected photo file not found', sourcePath);
    }

    final photoDir = await _resolvePhotoDir();
    final ext =
        p.extension(sourcePath).isNotEmpty ? p.extension(sourcePath) : '.jpg';
    final destPath = p.join(photoDir.path, '$photoId$ext');
    await sourceFile.copy(destPath);
    return destPath;
  }

  /// Checks whether the local photo file currently exists on disk.
  Future<bool> exists(String localPath) async {
    if (localPath.trim().isEmpty) return false;
    return File(localPath).exists();
  }

  /// Deletes [localPath] only if it is inside the `orna/photos` namespace.
  /// Callers must verify no other active `orna_photos` row references [localPath].
  Future<void> deletePhotoFileIfOrphaned(String localPath) async {
    if (localPath.trim().isEmpty) return;
    final photoDir = await _resolvePhotoDir();
    final canonicalDir = p.canonicalize(photoDir.path);
    final canonicalTarget = p.canonicalize(localPath);
    if (!canonicalTarget.startsWith('$canonicalDir${p.separator}')) {
      // Never delete files outside Orna's dedicated photo storage namespace.
      return;
    }
    final file = File(canonicalTarget);
    if (await file.exists()) {
      await file.delete();
    }
  }
}