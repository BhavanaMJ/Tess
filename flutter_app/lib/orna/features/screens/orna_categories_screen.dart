import 'package:flutter/material.dart';
import '../../domain/models/orna_category.dart';
import '../../theme/orna_colors.dart';
import '../controller/orna_controller.dart';

/// ORN-07: Manage Orna jewellery categories (create, rename, delete safely).
class OrnaCategoriesScreen extends StatelessWidget {
  final OrnaController controller;
  final ValueChanged<String>? onSelectCategory;

  const OrnaCategoriesScreen({
    super.key,
    required this.controller,
    this.onSelectCategory,
  });

  Future<void> _showCategoryDialog(BuildContext context,
      {OrnaCategory? existing}) async {
    final textController = TextEditingController(text: existing?.name ?? '');
    String? inlineError;

    await showDialog<void>(
      context: context,
      builder: (dialogContext) {
        return StatefulBuilder(
          builder: (ctx, setDialogState) {
            return AlertDialog(
              title:
                  Text(existing == null ? 'New Category' : 'Rename Category'),
              content: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  TextField(
                    controller: textController,
                    autofocus: true,
                    decoration: InputDecoration(
                      labelText: 'Category name',
                      hintText: 'e.g. Nose Pins',
                      errorText: inlineError,
                    ),
                  ),
                ],
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.of(dialogContext).pop(),
                  child: const Text('Cancel'),
                ),
                FilledButton(
                  onPressed: () async {
                    try {
                      if (existing == null) {
                        await controller.createCategory(textController.text);
                      } else {
                        await controller.updateCategory(
                            existing.id, textController.text);
                      }
                      if (dialogContext.mounted) {
                        Navigator.of(dialogContext).pop();
                      }
                    } catch (e) {
                      setDialogState(() {
                        inlineError = e.toString();
                      });
                    }
                  },
                  child: Text(existing == null ? 'Create' : 'Save'),
                ),
              ],
            );
          },
        );
      },
    );
  }

  Future<void> _confirmDelete(
      BuildContext context, OrnaCategory category) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete Category?'),
        content: Text(
          'Delete "${category.name}"? Any jewellery items in this category will be preserved as Uncategorized.',
        ),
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

    if (confirmed == true) {
      await controller.deleteCategory(category.id);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final categories = controller.categories;
        final countsById = <String, int>{
          for (final c in controller.summary.categoryCounts)
            if (c.categoryId != null) c.categoryId!: c.count,
        };

        return Scaffold(
          appBar: AppBar(
            title: const Text('Categories'),
            actions: [
              IconButton(
                tooltip: 'Add Category',
                icon: const Icon(Icons.add),
                onPressed: () => _showCategoryDialog(context),
              ),
            ],
          ),
          body: categories.isEmpty
              ? Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(Icons.category_outlined,
                          size: 48, color: OrnaColors.warmGold),
                      const SizedBox(height: 12),
                      const Text('No categories yet'),
                      const SizedBox(height: 12),
                      FilledButton.icon(
                        onPressed: () => _showCategoryDialog(context),
                        icon: const Icon(Icons.add),
                        label: const Text('Create Category'),
                      ),
                    ],
                  ),
                )
              : ListView.separated(
                  padding: const EdgeInsets.all(16),
                  itemCount: categories.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 8),
                  itemBuilder: (context, index) {
                    final cat = categories[index];
                    final count = countsById[cat.id] ?? 0;
                    return Card(
                      child: ListTile(
                        leading: CircleAvatar(
                          backgroundColor:
                              OrnaColors.softGold.withValues(alpha: 0.35),
                          child: const Icon(Icons.diamond_outlined,
                              color: OrnaColors.warmGold),
                        ),
                        title: Text(cat.name),
                        subtitle: Text(
                          '$count ${count == 1 ? 'item' : 'items'}${cat.isDefault ? ' • Default' : ' • Custom'}',
                        ),
                        onTap: onSelectCategory == null
                            ? null
                            : () => onSelectCategory!(cat.id),
                        trailing: PopupMenuButton<String>(
                          onSelected: (action) {
                            if (action == 'rename') {
                              _showCategoryDialog(context, existing: cat);
                            } else if (action == 'delete') {
                              _confirmDelete(context, cat);
                            }
                          },
                          itemBuilder: (_) => const [
                            PopupMenuItem(
                                value: 'rename', child: Text('Rename')),
                            PopupMenuItem(
                                value: 'delete', child: Text('Delete')),
                          ],
                        ),
                      ),
                    );
                  },
                ),
        );
      },
    );
  }
}