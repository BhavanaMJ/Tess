import 'dart:io';
import 'package:flutter/material.dart';

import '../../domain/models/orna_item.dart';
import '../../theme/orna_colors.dart';
import '../../utils/orna_formatter.dart';
import '../../widgets/orna_photo_thumbnail.dart';
import '../controller/orna_controller.dart';
import 'orna_item_form_screen.dart';

/// ORN-04 (Jewellery Details) & ORN-09 (Delete Jewellery).
class OrnaDetailScreen extends StatefulWidget {
  final OrnaController controller;
  final String itemId;

  const OrnaDetailScreen({
    super.key,
    required this.controller,
    required this.itemId,
  });

  @override
  State<OrnaDetailScreen> createState() => _OrnaDetailScreenState();
}

class _OrnaDetailScreenState extends State<OrnaDetailScreen> {
  OrnaItem? _item;
  bool _isLoading = true;
  bool _isDeleting = false;
  bool _isLoggingWear = false;
  List<Map<String, Object?>> _wearHistory = const [];
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final loaded = await widget.controller.loadItem(widget.itemId);
      final history = await widget.controller.listWearHistory(itemId: widget.itemId);
      if (mounted) {
        setState(() {
          _item = loaded;
          _wearHistory = history;
          _isLoading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString();
          _isLoading = false;
        });
      }
    }
  }

  Future<void> _logWear() async {
    if (_isLoggingWear || _isDeleting) return;
    setState(() => _isLoggingWear = true);
    try {
      await widget.controller.recordWear([widget.itemId]);
      await _load();
    } catch (error) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Could not log wear: $error')),
      );
    } finally {
      if (mounted) setState(() => _isLoggingWear = false);
    }
  }

  Future<void> _confirmAndDelete() async {
    if (_isDeleting || _item == null) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete Jewellery?'),
        content: Text(
            'Are you sure you want to remove "${_item!.name}" from your collection?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            style:
                FilledButton.styleFrom(backgroundColor: OrnaColors.rubyError),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );

    if (confirmed != true) return;

    setState(() => _isDeleting = true);
    try {
      await widget.controller.deleteItem(widget.itemId);
      if (mounted) {
        Navigator.of(context).pop(true);
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _isDeleting = false;
          _error = e.toString();
        });
      }
    }
  }

  void _openFullPhoto(String path) {
    showDialog<void>(
      context: context,
      builder: (ctx) => Dialog(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (File(path).existsSync())
              Image.file(File(path), fit: BoxFit.contain)
            else
              const Padding(
                padding: EdgeInsets.all(32),
                child: Column(
                  children: [
                    Icon(Icons.broken_image_outlined, size: 48),
                    SizedBox(height: 8),
                    Text('Photo file is missing on device.'),
                  ],
                ),
              ),
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Close'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Jewellery Details'),
        actions: _item == null
            ? null
            : [
                IconButton(
                  tooltip: 'Edit',
                  icon: const Icon(Icons.edit_outlined),
                  onPressed: () async {
                    final result = await Navigator.of(context).push<OrnaItem>(
                      MaterialPageRoute(
                        builder: (_) => OrnaItemFormScreen(
                          controller: widget.controller,
                          existingItem: _item,
                        ),
                      ),
                    );
                    if (result != null) {
                      await _load();
                    }
                  },
                ),
                IconButton(
                  tooltip: 'Delete',
                  icon: const Icon(Icons.delete_outline,
                      color: OrnaColors.rubyError),
                  onPressed: _isDeleting ? null : _confirmAndDelete,
                ),
              ],
      ),
      body: _buildBody(context),
    );
  }

  Widget _buildBody(BuildContext context) {
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return Center(child: Text(_error!));
    }
    final item = _item;
    if (item == null) {
      return const Center(child: Text('Jewellery item not found.'));
    }

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (item.photos.isNotEmpty) ...[
          SizedBox(
            height: 180,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: item.photos.length,
              separatorBuilder: (_, __) => const SizedBox(width: 12),
              itemBuilder: (context, index) {
                final photo = item.photos[index];
                return GestureDetector(
                  onTap: () => _openFullPhoto(photo.localPath),
                  child: OrnaPhotoThumbnail(
                    localPath: photo.localPath,
                    width: 180,
                    height: 180,
                    borderRadius: BorderRadius.circular(16),
                  ),
                );
              },
            ),
          ),
          const SizedBox(height: 16),
        ],
        Text(
          item.name,
          style: Theme.of(context)
              .textTheme
              .headlineSmall
              ?.copyWith(fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 8),
        Align(
          alignment: Alignment.centerLeft,
          child: Chip(
            avatar: const Icon(Icons.category_outlined, size: 16),
            label: Text(item.categoryName ?? 'Uncategorized'),
          ),
        ),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Confirmed wears: ${_wearHistory.length}'),
                FilledButton.icon(
                  onPressed: _isLoggingWear ? null : _logWear,
                  icon: const Icon(Icons.check),
                  label: const Text('Log wear now'),
                ),
                ..._wearHistory.map((row) => Text(
                  DateTime.parse(row['worn_at'] as String).toLocal().toString().split('.').first,
                )),
              ],
            ),
          ),
        ),
        if (item.notes != null && item.notes!.isNotEmpty) ...[
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Description & Notes',
                      style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 6),
                  Text(item.notes!),
                ],
              ),
            ),
          ),
        ],
        if (item.purchasePrice != null ||
            item.estimatedValue != null ||
            item.purchaseDate != null) ...[
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Purchase & Valuation',
                      style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 8),
                  if (item.purchasePrice != null)
                    _DetailRow(
                      label: 'Purchase Price',
                      value: OrnaFormatter.formatInr(item.purchasePrice),
                    ),
                  if (item.estimatedValue != null)
                    _DetailRow(
                      label: 'Estimated Value (User-entered)',
                      value: OrnaFormatter.formatInr(item.estimatedValue),
                    ),
                  if (item.purchaseDate != null)
                    _DetailRow(
                      label: 'Purchase Date',
                      value: OrnaFormatter.formatIsoDate(item.purchaseDate),
                    ),
                ],
              ),
            ),
          ),
        ],
        if (item.metalDetails != null) ...[
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Metal Details',
                      style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 8),
                  _DetailRow(
                      label: 'Metal Type', value: item.metalDetails!.metalType),
                  if (item.metalDetails!.purity != null)
                    _DetailRow(
                        label: 'Purity / Karat',
                        value: item.metalDetails!.purity!),
                  if (item.metalDetails!.weightGrams != null)
                    _DetailRow(
                      label: 'Weight',
                      value: '${item.metalDetails!.weightGrams} g',
                    ),
                  if (item.metalDetails!.hallmark != null)
                    _DetailRow(
                        label: 'Hallmark', value: item.metalDetails!.hallmark!),
                  if (item.metalDetails!.finish != null)
                    _DetailRow(
                        label: 'Finish', value: item.metalDetails!.finish!),
                ],
              ),
            ),
          ),
        ],
        if (item.gemstoneDetails.isNotEmpty) ...[
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Gemstone Details',
                      style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 8),
                  ...item.gemstoneDetails.map(
                    (gem) => Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(gem.stoneType,
                              style:
                                  const TextStyle(fontWeight: FontWeight.w600)),
                          if (gem.cut != null)
                            _DetailRow(label: 'Cut', value: gem.cut!),
                          if (gem.caratWeight != null)
                            _DetailRow(
                                label: 'Carat', value: '${gem.caratWeight} ct'),
                          if (gem.color != null)
                            _DetailRow(label: 'Colour', value: gem.color!),
                          if (gem.clarity != null)
                            _DetailRow(label: 'Clarity', value: gem.clarity!),
                          if (gem.stoneCount != null)
                            _DetailRow(
                                label: 'Count', value: '${gem.stoneCount}'),
                          if (gem.setting != null)
                            _DetailRow(label: 'Setting', value: gem.setting!),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }
}

class _DetailRow extends StatelessWidget {
  final String label;
  final String value;

  const _DetailRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: const TextStyle(color: OrnaColors.mutedSlate)),
          Text(value, style: const TextStyle(fontWeight: FontWeight.w500)),
        ],
      ),
    );
  }
}