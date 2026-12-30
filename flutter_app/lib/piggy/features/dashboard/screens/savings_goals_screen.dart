import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/screens/challenges_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/emergency_fund_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/savings_streaks_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/wishlist_planner_screen.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/interactive_jar_visual.dart';
import '../../../widgets/piggy_button.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../controllers/piggy_dashboard_controller.dart';
import '../models/dashboard_models.dart';
import '../services/piggy_api_service.dart';
import 'jar_details_screen.dart';

class SavingsGoalsScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const SavingsGoalsScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<SavingsGoalsScreen> createState() => _SavingsGoalsScreenState();
}

class _SavingsGoalsScreenState extends State<SavingsGoalsScreen> {
  late final PiggyApiService _api;
  List<SavingsJarModel>? _allJars;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _api = widget.apiService ?? PiggyApiService();
    _loadJars();
  }

  Future<void> _loadJars() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final localJars = widget.controller.localJarsRepository;
      final jars = localJars != null
          ? await localJars.listJars()
          : await _api.listSavingsJars();
      if (mounted) setState(() => _allJars = jars);
    } catch (e) {
      if (mounted) {
        setState(() {
          _allJars = widget.controller.data?.savingsGoals.jars;
          _error = _allJars == null ? e.toString() : null;
        });
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _showAddSavingsDialog(BuildContext context, SavingsJarModel jar) async {
    final addCtrl = TextEditingController();
    final formKey = GlobalKey<FormState>();
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Add Savings to ${jar.name}'),
        scrollable: true,
        content: Form(
          key: formKey,
          child: TextFormField(
            controller: addCtrl,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Amount to Add (₹)'),
            validator: (v) {
              final val = double.tryParse((v ?? '').trim());
              return (val == null || val <= 0) ? 'Enter amount > 0' : null;
            },
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              final localJars = widget.controller.localJarsRepository;
              if (localJars != null) {
                await localJars.contributeToJar(
                  jar.id,
                  amount: addCtrl.text.trim(),
                );
              } else {
                await _api.contributeToJar(
                  jar.id,
                  amount: addCtrl.text.trim(),
                  idempotencyKey: 'ui_${DateTime.now().microsecondsSinceEpoch}',
                );
              }
              await widget.controller.loadDashboard(refresh: true);
              if (ctx.mounted) Navigator.pop(ctx);
              await _loadJars();
            },
            child: const Text('Add'),
          ),
        ],
      ),
    );
  }

  Future<void> _showEditJarDialog(BuildContext context, SavingsJarModel jar) async {
    final nameCtrl = TextEditingController(text: jar.name);
    final targetCtrl = TextEditingController(text: jar.targetAmount);
    final savedCtrl = TextEditingController(text: jar.savedAmount);
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Edit Savings Jar'),
        scrollable: true,
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextFormField(
                controller: nameCtrl,
                decoration: const InputDecoration(labelText: 'Goal Name'),
                validator: (v) => (v == null || v.trim().isEmpty) ? 'Enter a name' : null,
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: targetCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Target Amount (₹)'),
                validator: (v) {
                  final raw = (v ?? '').trim();
                  final val = double.tryParse(raw);
                  return !RegExp(r'^\d+(\.\d{1,2})?$').hasMatch(raw) ||
                          val == null || !val.isFinite || val <= 0
                      ? 'Enter a positive amount (up to 2 decimals)' : null;
                },
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: savedCtrl,
                readOnly: widget.controller.isLocalMode,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Saved Amount (₹)'),
                validator: (v) {
                  final val = double.tryParse((v ?? '').trim());
                  return (val == null || val < 0) ? 'Enter amount >= 0' : null;
                },
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              await widget.controller.updateSavingsJar(
                jar.id,
                name: nameCtrl.text.trim(),
                targetAmount: targetCtrl.text.trim(),
                savedAmount: widget.controller.isLocalMode ? null : savedCtrl.text.trim(),
              );
              if (ctx.mounted) Navigator.pop(ctx);
              await _loadJars();
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
  }

  Future<void> _confirmDeleteJar(BuildContext context, SavingsJarModel jar) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete Savings Jar?'),
        content: Text('Delete "${jar.name}"? This cannot be undone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await widget.controller.deleteSavingsJar(jar.id);
      await _loadJars();
    }
  }

  Future<void> _showCreateJarDialog(BuildContext context) async {
    final nameCtrl = TextEditingController();
    final targetCtrl = TextEditingController();
    final savedCtrl = TextEditingController(text: '0');
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Create Savings Jar'),
        scrollable: true,
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextFormField(
                controller: nameCtrl,
                decoration: const InputDecoration(labelText: 'Goal Name'),
                validator: (v) => (v == null || v.trim().isEmpty) ? 'Enter a name' : null,
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: targetCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Target Amount (₹)'),
                validator: (v) {
                  final raw = (v ?? '').trim();
                  final val = double.tryParse(raw);
                  return !RegExp(r'^\d+(\.\d{1,2})?$').hasMatch(raw) ||
                          val == null || !val.isFinite || val <= 0
                      ? 'Enter a positive amount (up to 2 decimals)' : null;
                },
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: savedCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Initial Saved Amount (₹)'),
                validator: (value) {
                  final raw = (value ?? '').trim();
                  if (raw.isEmpty) return null;
                  return RegExp(r'^\d+(\.\d{1,2})?$').hasMatch(raw)
                      ? null : 'Enter a non-negative amount (up to 2 decimals)';
                },
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              if (widget.controller.isSubmitting) return;
              try {
                await widget.controller.createSavingsJar(
                  name: nameCtrl.text.trim(),
                  targetAmount: targetCtrl.text.trim(),
                  savedAmount: savedCtrl.text.trim().isEmpty ? '0' : savedCtrl.text.trim(),
                );
                if (ctx.mounted) Navigator.pop(ctx);
                if (mounted) await _loadJars();
              } catch (error) {
                if (mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text('Could not create savings jar: $error')),
                  );
                }
              }
            },
            child: const Text('Create'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final jars = _allJars ?? widget.controller.data?.savingsGoals.jars ?? const <SavingsJarModel>[];
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Savings Jars'),
        actions: [
          IconButton(
            tooltip: 'Emergency Fund',
            icon: const Icon(Icons.shield_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => EmergencyFundScreen(
                  controller: widget.controller,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Savings Streaks',
            icon: const Icon(Icons.local_fire_department_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => SavingsStreaksScreen(
                  controller: widget.controller,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Challenges',
            icon: const Icon(Icons.emoji_events_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => ChallengesScreen(
                  controller: widget.controller,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Wishlist & Purchase Planner',
            icon: const Icon(Icons.shopping_bag_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => WishlistPlannerScreen(
                  controller: widget.controller,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Create Goal',
            icon: const Icon(Icons.add_rounded),
            onPressed: () => _showCreateJarDialog(context),
          ),
        ],
      ),
      body: _loading && _allJars == null
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? PiggyErrorState(message: _error!, onRetry: _loadJars)
              : jars.isEmpty
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(PiggySpacing.xl),
                        child: PiggyEmptyState(
                          icon: Icons.savings_outlined,
                          title: 'No savings jars yet',
                          message: 'Interactive Savings Jars will sync here. Create your first goal jar below.',
                          actionLabel: 'Create Savings Jar',
                          onAction: () => _showCreateJarDialog(context),
                        ),
                      ),
                    )
                  : RefreshIndicator(
                      onRefresh: _loadJars,
                      child: ListView.separated(
                        padding: const EdgeInsets.all(PiggySpacing.lg),
                        itemCount: jars.length + 1,
                        separatorBuilder: (_, __) => const SizedBox(height: PiggySpacing.md),
                        itemBuilder: (context, i) {
                          if (i == jars.length) {
                            return PiggyButton(
                              label: 'Create New Savings Jar',
                              icon: Icons.add_rounded,
                              expanded: true,
                              onPressed: () => _showCreateJarDialog(context),
                            );
                          }
                          final jar = jars[i];
                          return PiggyCard(
                            onTap: () async {
                              await Navigator.of(context).push(
                                MaterialPageRoute(
                                  builder: (_) => JarDetailsScreen(
                                    initialJar: jar,
                                    controller: widget.controller,
                                    apiService: _api,
                                  ),
                                ),
                              );
                              await _loadJars();
                            },
                            child: Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                InteractiveJarVisual(
                                  progressFraction: jar.progressFraction,
                                  progressPctText: PiggyFormatter.formatPercentage(jar.progressPct),
                                  isGoalReached: jar.status == 'GOAL_REACHED' || jar.status == 'COMPLETED',
                                  size: 64,
                                ),
                                const SizedBox(width: PiggySpacing.md),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Row(
                                        children: [
                                          Expanded(
                                            child: Text(jar.name, style: PiggyTypography.title(primary)),
                                          ),
                                          Text(
                                            jar.status,
                                            style: PiggyTypography.caption(secondary, fontSize: 10),
                                          ),
                                        ],
                                      ),
                                      const SizedBox(height: PiggySpacing.xs),
                                      Text(
                                        '${PiggyFormatter.formatInr(jar.savedAmount)} of ${PiggyFormatter.formatInr(jar.targetAmount)}',
                                        style: PiggyTypography.body(secondary),
                                      ),
                                      if (jar.estimatedCompletionDate != null) ...[
                                        const SizedBox(height: PiggySpacing.xs),
                                        Text(
                                          'Est. ${PiggyFormatter.formatIsoDate(jar.estimatedCompletionDate!)}',
                                          style: PiggyTypography.caption(PiggyColors.information),
                                        ),
                                      ],
                                      const SizedBox(height: PiggySpacing.sm),
                                      Row(
                                        children: [
                                          Expanded(
                                            child: PiggyButton(
                                              label: 'Add Savings',
                                              icon: Icons.add_rounded,
                                              variant: PiggyButtonVariant.income,
                                              onPressed: () => _showAddSavingsDialog(context, jar),
                                            ),
                                          ),
                                          const SizedBox(width: PiggySpacing.xs),
                                          IconButton(
                                            tooltip: 'Edit Jar',
                                            icon: const Icon(Icons.edit_outlined, size: 20),
                                            onPressed: () => _showEditJarDialog(context, jar),
                                          ),
                                          IconButton(
                                            tooltip: 'Delete Jar',
                                            icon: const Icon(Icons.delete_outline_rounded,
                                                size: 20, color: PiggyColors.expenses),
                                            onPressed: () => _confirmDeleteJar(context, jar),
                                          ),
                                        ],
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                            ),
                          );
                        },
                      ),
                    ),
    );
  }
}
