import 'dart:io';
import 'package:flutter/material.dart';
import '../theme/orna_colors.dart';

/// Displays a local Orna photo safely, falling back to a clean placeholder
/// when the file is missing or unreadable.
class OrnaPhotoThumbnail extends StatelessWidget {
  final String? localPath;
  final double width;
  final double height;
  final BorderRadius? borderRadius;

  const OrnaPhotoThumbnail({
    super.key,
    required this.localPath,
    this.width = 64,
    this.height = 64,
    this.borderRadius,
  });

  @override
  Widget build(BuildContext context) {
    final radius = borderRadius ?? BorderRadius.circular(12);
    final path = localPath;

    Widget content;
    if (path == null || path.trim().isEmpty || !File(path).existsSync()) {
      content = Container(
        width: width,
        height: height,
        color: OrnaColors.softGold.withValues(alpha: 0.25),
        child: const Icon(
          Icons.diamond_outlined,
          color: OrnaColors.warmGold,
        ),
      );
    } else {
      content = Image.file(
        File(path),
        width: width,
        height: height,
        fit: BoxFit.cover,
        errorBuilder: (_, __, ___) => Container(
          width: width,
          height: height,
          color: OrnaColors.softGold.withValues(alpha: 0.25),
          child: const Icon(
            Icons.broken_image_outlined,
            color: OrnaColors.mutedSlate,
          ),
        ),
      );
    }

    return ClipRRect(borderRadius: radius, child: content);
  }
}

