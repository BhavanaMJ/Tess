import 'package:flutter/material.dart';

import '../../theme/orna_colors.dart';
import '../../utils/orna_formatter.dart';
import '../../widgets/orna_photo_thumbnail.dart';
import '../controller/orna_controller.dart';
import 'orna_detail_screen.dart';
import 'orna_item_form_screen.dart';

/// ORN-01: Jewellery Dashboard displaying real SQLite collection totals,
/// category counts, user-entered valuation (when present), and metal summaries.
class OrnaDashboardScreen extends StatelessWidget {
  final OrnaController controller;
  final VoidCallback onOpenCatalogue;
  final ValueChanged<String?> onOpenCategoryInCatalogue;

  const OrnaDashboardScreen({
    super.key,
    required this.controller,
    required this.onOpenCatalogue,
    required this.onOpenCategoryInCatalogue,
  });

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final summary = controller.summary;

        return Scaffold(
          appBar: AppBar(
            title: const Text('Orna'),
            actions: [
              IconButton(
                tooltip: 'Catalogue',
                icon: const Icon(Icons.grid_view_outlined),
                onPressed: onOpenCatalogue,
              ),
            ],
          ),
          body: _buildBody(context, summary),
        );
      },
    );
  }

  Widget _buildBody(BuildContext context, dynamic summary) {
    if (controller.isLoading && controller.summary.totalItems == 0) {
      return const Center(child: CircularProgressIndicator());
    }

    if (controller.errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.error_outline,
                  size: 48, color: OrnaColors.rubyError),
              const SizedBox(height: 12),
              Text(controller.errorMessage!, textAlign: TextAlign.center),
              const SizedBox(height: 12),
              FilledButton(
                onPressed: controller.loadAll,
                child: const Text('Retry'),
              ),
            ],
          ),
        ),
      );
    }

    if (controller.summary.totalItems == 0) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.diamond_outlined,
                  size: 64, color: OrnaColors.warmGold),
              const SizedBox(height: 16),
              Text(
                'Your Jewellery Vault is Empty',
                style: Theme.of(context).textTheme.titleLarge,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 8),
              const Text(
                'Start adding your rings, necklaces, earrings, or heirlooms. '
                'Photos, metal purity, and gemstone details are always optional.',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 20),
              FilledButton.icon(
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) =>
                          OrnaItemFormScreen(controller: controller),
                    ),
                  );
                },
                icon: const Icon(Icons.add),
                label: const Text('Add First Jewellery'),
              ),
            ],
          ),
        ),
      );
    }

    final s = controller.summary;

    return RefreshIndicator(
      onRefresh: controller.loadAll,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        children: [
          // Collection Overview Card
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'Total Jewellery Items',
                            style: TextStyle(color: OrnaColors.mutedSlate),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            '${s.totalItems}',
                            style: Theme.of(context)
                                .textTheme
                                .headlineMedium
                                ?.copyWith(fontWeight: FontWeight.bold),
                          ),
                        ],
                      ),
                      FilledButton.icon(
                        onPressed: () {
                          Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) =>
                                  OrnaItemFormScreen(controller: controller),
                            ),
                          );
                        },
                        icon: const Icon(Icons.add),
                        label: const Text('Add'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Wrap(
                    spacing: 12,
                    runSpacing: 8,
                    children: [
                      _MetricPill(
                        label: 'With Photos',
                        value: '${s.itemsWithPhotosCount}',
                      ),
                      _MetricPill(
                        label: 'With Gemstones',
                        value: '${s.itemsWithGemstonesCount}',
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),

          // User-entered Valuation Summary (shown ONLY when user entered values)
          if (s.totalPurchaseValue != null ||
              s.totalEstimatedValue != null) ...[
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Recorded Valuation (User-entered)',
                      style: TextStyle(fontWeight: FontWeight.w600),
                    ),
                    const SizedBox(height: 10),
                    if (s.totalPurchaseValue != null)
                      _SummaryLine(
                        label:
                            'Recorded Purchase Total (${s.itemsWithPurchasePriceCount} items)',
                        value: OrnaFormatter.formatInr(s.totalPurchaseValue),
                      ),
                    if (s.totalEstimatedValue != null)
                      _SummaryLine(
                        label:
                            'Estimated Value Total (${s.itemsWithEstimatedValueCount} items)',
                        value: OrnaFormatter.formatInr(s.totalEstimatedValue),
                      ),
                  ],
                ),
              ),
            ),
          ],

          // Category-wise Counts
          if (s.categoryCounts.isNotEmpty) ...[
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('By Category',
                    style: Theme.of(context).textTheme.titleMedium),
                TextButton(
                  onPressed: onOpenCatalogue,
                  child: const Text('View All'),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: s.categoryCounts
                  .map(
                    (c) => ActionChip(
                      label: Text('${c.categoryName} (${c.count})'),
                      onPressed: () => onOpenCategoryInCatalogue(c.categoryId),
                    ),
                  )
                  .toList(),
            ),
          ],

          // Metal Summary (shown ONLY when metal details exist)
          if (s.metalSummaries.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('By Metal', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  children: s.metalSummaries
                      .map(
                        (m) => _SummaryLine(
                          label:
                              '${m.metalType} (${m.itemCount} ${m.itemCount == 1 ? 'item' : 'items'})',
                          value: m.totalWeightGrams != null
                              ? '${m.totalWeightGrams!.toStringAsFixed(2)} g'
                              : 'Weight not recorded',
                        ),
                      )
                      .toList(),
                ),
              ),
            ),
          ],

          // Recent Items
          if (s.recentItems.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('Recently Updated',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            ...s.recentItems.map(
              (item) => Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Card(
                  child: ListTile(
                    leading: OrnaPhotoThumbnail(
                      localPath: item.photos.isNotEmpty
                          ? item.photos.first.localPath
                          : null,
                      width: 48,
                      height: 48,
                    ),
                    title: Text(item.name),
                    subtitle: Text(item.categoryName ?? 'Uncategorized'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => OrnaDetailScreen(
                            controller: controller,
                            itemId: item.id,
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _MetricPill extends StatelessWidget {
  final String label;
  final String value;

  const _MetricPill({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: OrnaColors.softGold.withValues(alpha: 0.28),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text('$label: $value',
          style: const TextStyle(fontWeight: FontWeight.w500)),
    );
  }
}

class _SummaryLine extends StatelessWidget {
  final String label;
  final String value;

  const _SummaryLine({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Expanded(child: Text(label)),
          Text(value, style: const TextStyle(fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}