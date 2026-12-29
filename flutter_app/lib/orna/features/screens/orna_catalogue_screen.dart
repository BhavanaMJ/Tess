import 'package:flutter/material.dart';
import '../../theme/orna_colors.dart';
import '../../utils/orna_formatter.dart';
import '../../widgets/orna_photo_thumbnail.dart';
import '../controller/orna_controller.dart';
import 'orna_detail_screen.dart';
import 'orna_item_form_screen.dart';

/// Night 1 Catalogue view providing category-filtered access to jewellery items.
class OrnaCatalogueScreen extends StatelessWidget {
  final OrnaController controller;

  const OrnaCatalogueScreen({super.key, required this.controller});

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final items = controller.items;
        final categories = controller.categories;
        final selectedCat = controller.selectedCategoryId;

        return Scaffold(
          appBar: AppBar(
            title: const Text('Jewellery Catalogue'),
          ),
          body: Column(
            children: [
              SizedBox(
                height: 52,
                child: ListView(
                  scrollDirection: Axis.horizontal,
                  padding:
                      const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  children: [
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: FilterChip(
                        label: const Text('All'),
                        selected: selectedCat == null,
                        onSelected: (_) =>
                            controller.selectCategoryFilter(null),
                      ),
                    ),
                    ...categories.map(
                      (cat) => Padding(
                        padding: const EdgeInsets.only(right: 8),
                        child: FilterChip(
                          label: Text(cat.name),
                          selected: selectedCat == cat.id,
                          onSelected: (_) => controller.selectCategoryFilter(
                            selectedCat == cat.id ? null : cat.id,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: items.isEmpty
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(24),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(Icons.diamond_outlined,
                                  size: 52, color: OrnaColors.warmGold),
                              const SizedBox(height: 12),
                              Text(
                                selectedCat == null
                                    ? 'No jewellery items yet'
                                    : 'No items in this category',
                                style: Theme.of(context).textTheme.titleMedium,
                              ),
                              const SizedBox(height: 8),
                              const Text(
                                'Add a piece manually — photos, metal, and gemstone details are optional.',
                                textAlign: TextAlign.center,
                              ),
                              const SizedBox(height: 16),
                              FilledButton.icon(
                                onPressed: () {
                                  Navigator.of(context).push(
                                    MaterialPageRoute(
                                      builder: (_) => OrnaItemFormScreen(
                                          controller: controller),
                                    ),
                                  );
                                },
                                icon: const Icon(Icons.add),
                                label: const Text('Add Jewellery'),
                              ),
                            ],
                          ),
                        ),
                      )
                    : ListView.separated(
                        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
                        itemCount: items.length,
                        separatorBuilder: (_, __) => const SizedBox(height: 10),
                        itemBuilder: (context, index) {
                          final item = items[index];
                          final primaryPhoto = item.photos.isNotEmpty
                              ? item.photos.first.localPath
                              : null;
                          final subtitleParts = <String>[
                            item.categoryName ?? 'Uncategorized',
                            if (item.metalDetails != null)
                              item.metalDetails!.metalType,
                            if (item.estimatedValue != null)
                              OrnaFormatter.formatInr(item.estimatedValue)
                            else if (item.purchasePrice != null)
                              OrnaFormatter.formatInr(item.purchasePrice),
                          ];

                          return Card(
                            child: ListTile(
                              contentPadding: const EdgeInsets.all(12),
                              leading:
                                  OrnaPhotoThumbnail(localPath: primaryPhoto),
                              title: Text(
                                item.name,
                                style: const TextStyle(
                                    fontWeight: FontWeight.w600),
                              ),
                              subtitle: Text(subtitleParts.join(' • ')),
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
                          );
                        },
                      ),
              ),
            ],
          ),
        );
      },
    );
  }
}