import 'package:tess/piggy/data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/screens/affordability_checker_screen.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class WishlistPlannerScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const WishlistPlannerScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<WishlistPlannerScreen> createState() => _WishlistPlannerScreenState();
}

class _WishlistPlannerScreenState extends State<WishlistPlannerScreen> {
  late final PiggyApiService _api;
  List<WishlistItemModel> _items = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _api = widget.controller.localRepository != null
        ? PiggyLocalToolsService(widget.controller.localRepository!)
        : widget.apiService ?? PiggyApiService();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final items = await _api.listWishlistItems();
      if (!mounted) return;
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString();
        _loading = false;
      });
    }
  }

  Future<void> _openCreateDialog() async {
    final nameCtrl = TextEditingController();
    final priceCtrl = TextEditingController();
    String priority = 'MEDIUM';
    String? plannedDate;
    bool saving = false;
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('New Wishlist Item'),
          content: Form(
            key: formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextFormField(
                  controller: nameCtrl,
                  decoration: const InputDecoration(labelText: 'Item Name'),
                  validator: (v) =>
                      (v == null || v.trim().isEmpty) ? 'Enter a name' : null,
                ),
                const SizedBox(height: PiggySpacing.sm),
                TextFormField(
                  controller: priceCtrl,
                  keyboardType:
                      const TextInputType.numberWithOptions(decimal: true),
                  decoration:
                      const InputDecoration(labelText: 'Estimated Price (₹)'),
                  validator: (v) {
                    final val = double.tryParse((v ?? '').trim());
                    return (val == null || val <= 0) ? 'Enter price > 0' : null;
                  },
                ),
                TextButton.icon(
                  icon: const Icon(Icons.calendar_today_outlined),
                  label: Text(plannedDate ?? 'Choose planned date (optional)'),
                  onPressed: () async {
                    final now = DateTime.now();
                    final chosen = await showDatePicker(context: ctx, initialDate:now,
                      firstDate:DateTime(now.year,now.month,now.day),lastDate:DateTime(now.year+10));
                    if (chosen != null && ctx.mounted) setDialogState(() =>
                      plannedDate=chosen.toIso8601String().split('T').first);
                  },
                ),
                const SizedBox(height: PiggySpacing.sm),
                DropdownButtonFormField<String>(
                  initialValue: priority,
                  decoration: const InputDecoration(labelText: 'Priority'),
                  items: const [
                    DropdownMenuItem(value: 'LOW', child: Text('Low')),
                    DropdownMenuItem(value: 'MEDIUM', child: Text('Medium')),
                    DropdownMenuItem(value: 'HIGH', child: Text('High')),
                    DropdownMenuItem(
                        value: 'ESSENTIAL', child: Text('Essential')),
                  ],
                  onChanged: (v) =>
                      setDialogState(() => priority = v ?? 'MEDIUM'),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('Cancel')),
            ElevatedButton(
              onPressed: saving ? null : () async {
                if (!(formKey.currentState?.validate() ?? false)) return;
                setDialogState(() => saving=true);
                try {
                await _api.createWishlistItem(
                  name: nameCtrl.text.trim(),
                  estimatedPrice: priceCtrl.text.trim(),
                  priority: priority,desiredPurchaseDate:plannedDate,
                );
                if (ctx.mounted) Navigator.pop(ctx);
                if (mounted) await _load();
                } catch (e) {
                  if (ctx.mounted) {
                    setDialogState(() => saving=false);
                    ScaffoldMessenger.of(ctx).showSnackBar(SnackBar(content:Text('$e')));
                  }
                }
              },
              child: const Text('Add'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _showAffordability(WishlistItemModel item) async {
    try {
      final aff = await _api.assessWishlistAffordability(item.id);
      if (!mounted) return;
      Color badgeColor = PiggyColors.information;
      if (aff.outcome == 'COMFORTABLE') badgeColor = PiggyColors.income;
      if (aff.outcome == 'AFFORDABLE_WITH_CAUTION') {
        badgeColor = PiggyColors.warning;
      }
      if (aff.outcome == 'NOT_RECOMMENDED') badgeColor = PiggyColors.expenses;

      await showModalBottomSheet<void>(
        context: context,
        builder: (ctx) => Padding(
          padding: const EdgeInsets.all(PiggySpacing.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Chip(
                label: Text(aff.outcome.replaceAll('_', ' ')),
                backgroundColor: badgeColor.withValues(alpha: 0.15),
              ),
              const SizedBox(height: PiggySpacing.sm),
              Text(item.name, style: Theme.of(ctx).textTheme.titleLarge),
              const SizedBox(height: PiggySpacing.sm),
              Text(aff.explanation),
              const SizedBox(height: PiggySpacing.sm),
              Text(
                'Available: ₹${aff.availableBalance} | Bills/Pending: ₹${aff.upcomingBillsTotal} | Projected: ₹${aff.remainingProjectedBalance}',
                style: Theme.of(ctx).textTheme.bodySmall,
              ),
              const SizedBox(height: PiggySpacing.sm),
              Text(aff.limitations, style: Theme.of(ctx).textTheme.bodySmall),
            ],
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  Future<void> _completePurchase(WishlistItemModel item) async {
    final priceCtrl = TextEditingController(text: item.estimatedPrice);
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Complete Purchase: ${item.name}'),
        content: TextField(
          controller: priceCtrl,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          decoration: const InputDecoration(labelText: 'Actual Amount Paid (₹)'),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              await _api.completeWishlistPurchase(
                item.id,
                actualPrice: priceCtrl.text.trim(),
                category: item.category,
              );
              if (ctx.mounted) Navigator.pop(ctx);
              await _load();
              await widget.controller.loadDashboard();
            },
            child: const Text('Confirm Purchase'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Wishlist & Purchase Planner'),
        actions: [
          IconButton(
            tooltip: 'Affordability Checker',
            icon: const Icon(Icons.calculate_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => AffordabilityCheckerScreen(
                  controller: widget.controller,
                  apiService: _api,
                ),
              ),
            ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openCreateDialog,
        icon: const Icon(Icons.add),
        label: const Text('Add Item'),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(_error!),
                      const SizedBox(height: PiggySpacing.sm),
                      ElevatedButton(
                          onPressed: _load, child: const Text('Retry')),
                    ],
                  ),
                )
              : _items.isEmpty
                  ? const Center(
                      child: Text(
                        'Your wishlist is empty. Tap + Add Item to plan a future purchase.',
                        textAlign: TextAlign.center,
                      ),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(PiggySpacing.md),
                      itemCount: _items.length,
                      itemBuilder: (ctx, idx) {
                        final item = _items[idx];
                        final purchased = item.status == 'PURCHASED';
                        return Card(
                          margin:
                              const EdgeInsets.only(bottom: PiggySpacing.sm),
                          child: Padding(
                            padding: const EdgeInsets.all(PiggySpacing.md),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        item.name,
                                        style: Theme.of(ctx)
                                            .textTheme
                                            .titleMedium,
                                      ),
                                    ),
                                    Chip(label: Text(item.status)),
                                  ],
                                ),
                                Text(
                                    '₹${item.actualPrice ?? item.estimatedPrice} • ${item.priority}'),
                                if (item.desiredPurchaseDate != null) Text('Planned: ${item.desiredPurchaseDate}'),
                                if (!purchased) ...[
                                  const SizedBox(height: PiggySpacing.sm),
                                  Row(
                                    children: [
                                      OutlinedButton(
                                        onPressed: () =>
                                            _showAffordability(item),
                                        child:
                                            const Text('Check Affordability'),
                                      ),
                                      const SizedBox(width: PiggySpacing.sm),
                                      ElevatedButton(
                                        onPressed: () =>
                                            _completePurchase(item),
                                        child: const Text('Mark Purchased'),
                                      ),
                                    ],
                                  ),
                                ],
                              ],
                            ),
                          ),
                        );
                      },
                    ),
    );
  }
}


