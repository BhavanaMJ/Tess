import 'package:flutter/material.dart';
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

class JarDetailsScreen extends StatefulWidget {
  final SavingsJarModel initialJar;
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const JarDetailsScreen({
    super.key,
    required this.initialJar,
    required this.controller,
    this.apiService,
  });

  @override
  State<JarDetailsScreen> createState() => _JarDetailsScreenState();
}

class _JarDetailsScreenState extends State<JarDetailsScreen> {
  late final PiggyApiService _api;
  late SavingsJarModel _jar;
  JarProgressModel? _progress;
  List<JarActivityModel> _activities = [];
  bool _loading = true;
  bool _submitting = false;

  @override
  void initState() {
    super.initState();
    _api = widget.apiService ?? PiggyApiService();
    _jar = widget.initialJar;
    _loadDetails();
  }

  Future<void> _loadDetails() async {
    setState(() => _loading = true);
    try {
      final localJars = widget.controller.localJarsRepository;
      final prog = localJars != null
          ? await localJars.getJarProgress(_jar.id)
          : await _api.getJarProgress(_jar.id);
      final acts = localJars != null
          ? await localJars.listJarActivityModels(_jar.id)
          : await _api.listJarActivities(_jar.id);
      if (mounted) {
        setState(() {
          _progress = prog;
          _activities = acts;
        });
      }
    } catch (_) {
      // Keep initial jar view if progress endpoint is unavailable
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _showAmountDialog({required bool isContribution}) async {
    if (_submitting) return;
    final amtCtrl = TextEditingController();
    final noteCtrl = TextEditingController();
    final formKey = GlobalKey<FormState>();
    final availableInJar = double.tryParse(_jar.savedAmount) ?? 0.0;

    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(isContribution ? 'Add Money to ${_jar.name}' : 'Withdraw from ${_jar.name}'),
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (!isContribution) ...[
                Text(
                  'Available in jar: ${PiggyFormatter.formatInr(_jar.savedAmount)}',
                  style: PiggyTypography.caption(PiggyColors.secondaryTextOf(ctx), fontSize: 12),
                ),
                const SizedBox(height: PiggySpacing.sm),
              ],
              TextFormField(
                controller: amtCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Amount (INR ₹)', prefixText: '₹ '),
                validator: (v) {
                  final val = double.tryParse((v ?? '').trim());
                  if (val == null || val <= 0) return 'Enter an amount greater than ₹0';
                  if (!isContribution && val > availableInJar) {
                    return 'You only have ${PiggyFormatter.formatInr(_jar.savedAmount)} in this jar';
                  }
                  return null;
                },
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: noteCtrl,
                decoration: const InputDecoration(labelText: 'Note (optional)'),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              Navigator.pop(ctx);
              setState(() => _submitting = true);
              try {
                final localJars = widget.controller.localJarsRepository;
                final note = noteCtrl.text.trim().isEmpty ? null : noteCtrl.text.trim();
                final updated = localJars != null
                    ? (isContribution
                        ? await localJars.contributeToJar(
                            _jar.id,
                            amount: amtCtrl.text.trim(),
                            note: note,
                          )
                        : await localJars.withdrawFromJar(
                            _jar.id,
                            amount: amtCtrl.text.trim(),
                            note: note,
                          ))
                    : (isContribution
                        ? await _api.contributeToJar(
                            _jar.id,
                            amount: amtCtrl.text.trim(),
                            note: note,
                            idempotencyKey: 'ui_${DateTime.now().microsecondsSinceEpoch}',
                          )
                        : await _api.withdrawFromJar(
                            _jar.id,
                            amount: amtCtrl.text.trim(),
                            note: note,
                            idempotencyKey: 'ui_${DateTime.now().microsecondsSinceEpoch}',
                          ));
                if (mounted) setState(() => _jar = updated);
                await widget.controller.loadDashboard(refresh: true);
                await _loadDetails();
              } catch (e) {
                if (mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text(e.toString())),
                  );
                }
              } finally {
                if (mounted) setState(() => _submitting = false);
              }
            },
            child: Text(isContribution ? 'Contribute' : 'Withdraw'),
          ),
        ],
      ),
    );
  }

  Future<void> _showPurchaseDialog() async {
    final amtCtrl = TextEditingController(text: _jar.savedAmount);
    final descCtrl = TextEditingController(text: _jar.name);
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Confirm Purchase'),
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                'Confirming a purchase records an actual expense in Activity and deducts it from this jar.',
                style: PiggyTypography.caption(PiggyColors.secondaryTextOf(ctx), fontSize: 12),
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: descCtrl,
                decoration: const InputDecoration(labelText: 'Purchase Description'),
                validator: (v) => (v == null || v.trim().isEmpty) ? 'Enter description' : null,
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: amtCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Actual Purchase Amount (₹)'),
                validator: (v) {
                  final val = double.tryParse((v ?? '').trim());
                  return (val == null || val <= 0) ? 'Enter amount > 0' : null;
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
              Navigator.pop(ctx);
              setState(() => _submitting = true);
              try {
                final localJars = widget.controller.localJarsRepository;
                final today = DateTime.now().toIso8601String().split('T').first;
                final updated = localJars != null
                    ? await localJars.confirmJarPurchase(
                        _jar.id,
                        purchaseAmount: amtCtrl.text.trim(),
                        title: descCtrl.text.trim(),
                      )
                    : await _api.confirmJarPurchase(
                        _jar.id,
                        purchaseAmount: amtCtrl.text.trim(),
                        purchaseDate: today,
                        description: descCtrl.text.trim(),
                        idempotencyKey: 'buy_${DateTime.now().microsecondsSinceEpoch}',
                      );
                if (mounted) setState(() => _jar = updated);
                await widget.controller.loadDashboard(refresh: true);
                await _loadDetails();
              } catch (e) {
                if (mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text(e.toString())),
                  );
                }
              } finally {
                if (mounted) setState(() => _submitting = false);
              }
            },
            child: const Text('Confirm Expense'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);
    final isGoalReached = _jar.status == 'GOAL_REACHED';
    final isPaused = _jar.status == 'PAUSED';
    final isArchived = _jar.status == 'ARCHIVED';
    final isCompleted = _jar.status == 'COMPLETED';

    return Scaffold(
      appBar: AppBar(
        title: Text(_jar.name),
        actions: [
          if (!isCompleted)
            PopupMenuButton<String>(
              onSelected: (v) async {
                final localJars = widget.controller.localJarsRepository;
                if (localJars != null) {
                  if (v == 'pause') {
                    _jar = await localJars.updateJar(_jar.id, status: 'PAUSED');
                  } else if (v == 'resume') {
                    _jar = await localJars.updateJar(_jar.id, status: 'ACTIVE');
                  } else if (v == 'archive') {
                    _jar = await localJars.updateJar(_jar.id, status: 'ARCHIVED');
                  }
                } else {
                  if (v == 'pause') {
                    _jar = await _api.pauseJar(_jar.id);
                  } else if (v == 'resume') {
                    _jar = await _api.resumeJar(_jar.id);
                  } else if (v == 'archive') {
                    _jar = await _api.archiveJar(_jar.id);
                  }
                }
                if (mounted) setState(() {});
                await widget.controller.loadDashboard(refresh: true);
              },
              itemBuilder: (_) => [
                if (!isPaused && !isArchived)
                  const PopupMenuItem(value: 'pause', child: Text('Pause Jar')),
                if (isPaused)
                  const PopupMenuItem(value: 'resume', child: Text('Resume Jar')),
                if (isArchived)
                  const PopupMenuItem(value: 'resume', child: Text('Restore Jar')),
                if (!isArchived)
                  const PopupMenuItem(value: 'archive', child: Text('Archive Jar')),
              ],
            ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadDetails,
        child: ListView(
          padding: const EdgeInsets.all(PiggySpacing.lg),
          children: [
            if (isGoalReached)
              Container(
                margin: const EdgeInsets.only(bottom: PiggySpacing.md),
                padding: const EdgeInsets.all(PiggySpacing.md),
                decoration: BoxDecoration(
                  color: PiggyColors.income.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(PiggyRadius.md),
                  border: Border.all(color: PiggyColors.income.withValues(alpha: 0.4)),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.celebration_rounded, color: PiggyColors.income),
                    const SizedBox(width: PiggySpacing.md),
                    Expanded(
                      child: Text(
                        'Goal reached! Confirm your purchase when ready, or keep saving.',
                        style: PiggyTypography.body(primary, fontSize: 13, weight: FontWeight.w600),
                      ),
                    ),
                  ],
                ),
              ),
            PiggyCard(
              child: Column(
                children: [
                  InteractiveJarVisual(
                    progressFraction: _jar.progressFraction,
                    progressPctText: PiggyFormatter.formatPercentage(_jar.progressPct),
                    isGoalReached: isGoalReached || isCompleted,
                    size: 124,
                  ),
                  const SizedBox(height: PiggySpacing.md),
                  Text(
                    PiggyFormatter.formatInr(_jar.savedAmount),
                    style: PiggyTypography.displayAmount(primary, fontSize: 26),
                  ),
                  Text(
                    'of ${PiggyFormatter.formatInr(_jar.targetAmount)} · Status: ${_jar.status}',
                    style: PiggyTypography.body(secondary),
                  ),
                  if (_jar.estimatedCompletionDate != null) ...[
                    const SizedBox(height: PiggySpacing.xs),
                    Text(
                      'Est. completion: ${PiggyFormatter.formatIsoDate(_jar.estimatedCompletionDate!)}',
                      style: PiggyTypography.caption(PiggyColors.information),
                    ),
                  ],
                  const SizedBox(height: PiggySpacing.lg),
                  if (!isPaused && !isArchived && !isCompleted)
                    Row(
                      children: [
                        Expanded(
                          child: PiggyButton(
                            label: 'Contribute',
                            icon: Icons.add_rounded,
                            variant: PiggyButtonVariant.income,
                            isLoading: _submitting,
                            onPressed: () => _showAmountDialog(isContribution: true),
                          ),
                        ),
                        const SizedBox(width: PiggySpacing.md),
                        Expanded(
                          child: PiggyButton(
                            label: 'Withdraw',
                            icon: Icons.remove_rounded,
                            variant: PiggyButtonVariant.secondary,
                            isLoading: _submitting,
                            onPressed: () => _showAmountDialog(isContribution: false),
                          ),
                        ),
                      ],
                    ),
                  if (isGoalReached) ...[
                    const SizedBox(height: PiggySpacing.md),
                    PiggyButton(
                      label: 'Confirm Purchase',
                      icon: Icons.shopping_bag_outlined,
                      expanded: true,
                      isLoading: _submitting,
                      onPressed: _showPurchaseDialog,
                    ),
                  ],
                ],
              ),
            ),
            if (_progress != null) ...[
              const SizedBox(height: PiggySpacing.lg),
              PiggyCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Milestones', style: PiggyTypography.title(primary)),
                    const SizedBox(height: PiggySpacing.sm),
                    Wrap(
                      spacing: PiggySpacing.sm,
                      runSpacing: PiggySpacing.xs,
                      children: _progress!.milestones.map((m) {
                        return Chip(
                          avatar: Icon(
                            m.reached ? Icons.check_circle_rounded : Icons.radio_button_unchecked,
                            size: 16,
                            color: m.reached ? PiggyColors.income : secondary,
                          ),
                          label: Text(m.label),
                        );
                      }).toList(),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: PiggySpacing.lg),
            Text('Jar Activity History', style: PiggyTypography.title(primary)),
            const SizedBox(height: PiggySpacing.sm),
            if (_loading)
              const Center(child: Padding(padding: EdgeInsets.all(16), child: CircularProgressIndicator()))
            else if (_activities.isEmpty)
              const PiggyCard(
                child: PiggyEmptyState(
                  icon: Icons.history_rounded,
                  title: 'No jar activity yet',
                  message: 'Contributions, withdrawals, and purchases will appear here.',
                ),
              )
            else
              PiggyCard(
                child: Column(
                  children: _activities.map((a) {
                    final isAdd = a.activityType == 'CONTRIBUTION';
                    final color = a.isReversed
                        ? secondary
                        : (isAdd ? PiggyColors.income : PiggyColors.expenses);
                    return ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(
                        a.activityType + (a.isReversed ? ' (Reversed)' : ''),
                        style: PiggyTypography.body(primary, fontSize: 13, weight: FontWeight.w600),
                      ),
                      subtitle: Text(
                        a.note ?? PiggyFormatter.formatIsoDate(a.createdAt.split('T').first),
                        style: PiggyTypography.caption(secondary),
                      ),
                      trailing: Text(
                        '${isAdd ? '+' : '-'}${PiggyFormatter.formatInr(a.amount)}',
                        style: PiggyTypography.monoAmount(color, fontSize: 13),
                      ),
                    );
                  }).toList(),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

