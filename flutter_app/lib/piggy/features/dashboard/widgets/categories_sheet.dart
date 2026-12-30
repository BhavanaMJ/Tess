import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../widgets/piggy_button.dart';
import '../controllers/piggy_dashboard_controller.dart';
import '../models/dashboard_models.dart';

class CategoriesSheet extends StatefulWidget {
  final PiggyDashboardController controller;

  const CategoriesSheet({super.key, required this.controller});

  @override
  State<CategoriesSheet> createState() => _CategoriesSheetState();
}

class _CategoriesSheetState extends State<CategoriesSheet> {
  String _selectedType = 'EXPENSE';
  List<CategoryModel> _categories = [];
  bool _loading = true;
  bool _submitting = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final cats = await widget.controller.listCategories(
        transactionType: _selectedType,
      );
      if (mounted) {
        setState(() => _categories = cats);
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _showCreateCategoryDialog() async {
    final nameCtrl = TextEditingController();
    final formKey = GlobalKey<FormState>();
    final created = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('New $_selectedType Category'),
        content: Form(
          key: formKey,
          child: TextFormField(
            controller: nameCtrl,
            autofocus: true,
            decoration: const InputDecoration(labelText: 'Category name'),
            validator: (v) => (v == null || v.trim().isEmpty)
                ? 'Enter a category name'
                : null,
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              try {
                await widget.controller.createCategory(
                  name: nameCtrl.text.trim(),
                  transactionType: _selectedType,
                );
                if (ctx.mounted) Navigator.pop(ctx, true);
              } catch (e) {
                if (ctx.mounted) {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    SnackBar(content: Text(e.toString())),
                  );
                }
              }
            },
            child: const Text('Create'),
          ),
        ],
      ),
    );
    if (created == true) {
      await _load();
    }
  }

  Future<void> _showRenameCategoryDialog(CategoryModel cat) async {
    final nameCtrl = TextEditingController(text: cat.name);
    final formKey = GlobalKey<FormState>();
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Rename Category'),
        content: Form(
          key: formKey,
          child: TextFormField(
            controller: nameCtrl,
            autofocus: true,
            decoration: const InputDecoration(labelText: 'Category name'),
            validator: (v) => (v == null || v.trim().isEmpty)
                ? 'Enter a category name'
                : null,
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              try {
                await widget.controller.updateCategory(
                  cat.id,
                  name: nameCtrl.text.trim(),
                );
                if (ctx.mounted) Navigator.pop(ctx, true);
              } catch (e) {
                if (ctx.mounted) {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    SnackBar(content: Text(e.toString())),
                  );
                }
              }
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
    if (saved == true) {
      await _load();
    }
  }

  Future<void> _deleteCategory(CategoryModel cat) async {
    if (_submitting) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete Category?'),
        content: Text(
          'Delete "${cat.name}"? Existing transactions will be reassigned safely.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    setState(() => _submitting = true);
    try {
      await widget.controller.deleteCategory(cat.id);
      await _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Could not delete category: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  Future<void> _showAddSubcategoryDialog(CategoryModel cat) async {
    final nameCtrl = TextEditingController();
    final formKey = GlobalKey<FormState>();
    final added = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Add Subcategory to ${cat.name}'),
        content: Form(
          key: formKey,
          child: TextFormField(
            controller: nameCtrl,
            autofocus: true,
            decoration: const InputDecoration(labelText: 'Subcategory name'),
            validator: (v) => (v == null || v.trim().isEmpty)
                ? 'Enter a subcategory name'
                : null,
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              try {
                await widget.controller.createSubcategory(
                  categoryId: cat.id,
                  name: nameCtrl.text.trim(),
                );
                if (ctx.mounted) Navigator.pop(ctx, true);
              } catch (e) {
                if (ctx.mounted) {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    SnackBar(content: Text(e.toString())),
                  );
                }
              }
            },
            child: const Text('Add'),
          ),
        ],
      ),
    );
    if (added == true) {
      await _load();
    }
  }

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(PiggySpacing.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Categories',
                    style: PiggyTypography.heading(primary, fontSize: 18),
                  ),
                ),
                PiggyButton(
                  label: 'Add',
                  icon: Icons.add_rounded,
                  onPressed: _showCreateCategoryDialog,
                ),
              ],
            ),
            const SizedBox(height: PiggySpacing.md),
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'EXPENSE', label: Text('Expense')),
                ButtonSegment(value: 'INCOME', label: Text('Income')),
              ],
              selected: {_selectedType},
              onSelectionChanged: (s) {
                setState(() => _selectedType = s.first);
                _load();
              },
            ),
            const SizedBox(height: PiggySpacing.md),
            if (_loading)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: PiggySpacing.lg),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (_error != null)
              Text(_error!, style: PiggyTypography.body(PiggyColors.expenses))
            else
              ConstrainedBox(
                constraints: const BoxConstraints(maxHeight: 360),
                child: ListView.separated(
                  shrinkWrap: true,
                  itemCount: _categories.length,
                  separatorBuilder: (_, __) => const Divider(height: 1),
                  itemBuilder: (_, i) {
                    final cat = _categories[i];
                    return ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(cat.name),
                      subtitle: cat.subcategories.isEmpty
                          ? Text(
                              cat.isBuiltin ? 'Built-in' : 'Custom',
                              style: PiggyTypography.caption(secondary),
                            )
                          : Text(
                              cat.subcategories.map((s) => s.name).join(' · '),
                              style: PiggyTypography.caption(secondary),
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                            ),
                      trailing: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          if (widget.controller.isLocalMode)
                            IconButton(
                              tooltip: 'Add subcategory',
                              icon: const Icon(Icons.playlist_add_rounded,
                                  size: 20),
                              onPressed: () => _showAddSubcategoryDialog(cat),
                            ),
                          if (!cat.isBuiltin && widget.controller.isLocalMode)
                            IconButton(
                              tooltip: 'Rename category',
                              icon: const Icon(Icons.edit_outlined, size: 20),
                              onPressed: () => _showRenameCategoryDialog(cat),
                            ),
                          if (!cat.isBuiltin)
                            IconButton(
                              tooltip: 'Delete category',
                              icon: const Icon(
                                Icons.delete_outline_rounded,
                                size: 20,
                                color: PiggyColors.expenses,
                              ),
                              onPressed: () => _deleteCategory(cat),
                            ),
                        ],
                      ),
                    );
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }
}