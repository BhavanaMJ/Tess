import 'package:tess/piggy/data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class SavingsStreaksScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const SavingsStreaksScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<SavingsStreaksScreen> createState() => _SavingsStreaksScreenState();
}

class _SavingsStreaksScreenState extends State<SavingsStreaksScreen> {
  late final PiggyApiService _api;
  List<StreakModel> _streaks = [];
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
      final list = await _api.listStreaks();
      if (!mounted) return;
      setState(() {
        _streaks = list;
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
    final amtCtrl = TextEditingController();
    String cadence = 'WEEKLY';
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('New Savings Streak'),
          content: Form(
            key: formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextFormField(
                  controller: nameCtrl,
                  decoration: const InputDecoration(labelText: 'Streak Name'),
                  validator: (v) =>
                      (v == null || v.trim().isEmpty) ? 'Enter a name' : null,
                ),
                const SizedBox(height: PiggySpacing.sm),
                TextFormField(
                  controller: amtCtrl,
                  keyboardType:
                      const TextInputType.numberWithOptions(decimal: true),
                  decoration:
                      const InputDecoration(labelText: 'Min Contribution (₹)'),
                  validator: (v) {
                    final val = double.tryParse((v ?? '').trim());
                    return (val == null || val <= 0)
                        ? 'Enter amount > 0'
                        : null;
                  },
                ),
                const SizedBox(height: PiggySpacing.sm),
                DropdownButtonFormField<String>(
                  initialValue: cadence,
                  decoration: const InputDecoration(labelText: 'Cadence'),
                  items: const [
                    DropdownMenuItem(value: 'DAILY', child: Text('Daily')),
                    DropdownMenuItem(value: 'WEEKLY', child: Text('Weekly')),
                    DropdownMenuItem(value: 'MONTHLY', child: Text('Monthly')),
                  ],
                  onChanged: (v) =>
                      setDialogState(() => cadence = v ?? 'WEEKLY'),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                if (!(formKey.currentState?.validate() ?? false)) return;
                final today = DateTime.now().toIso8601String().split('T').first;
                await _api.createStreak(
                  name: nameCtrl.text.trim(),
                  cadence: cadence,
                  minAmount: amtCtrl.text.trim(),
                  startDate: today,
                );
                if (ctx.mounted) Navigator.pop(ctx);
                await _load();
              },
              child: const Text('Start Streak'),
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
        title: const Text('Savings Streaks'),
        actions: [
          IconButton(
            tooltip: 'Refresh Streaks',
            icon: const Icon(Icons.refresh),
            onPressed: _loading ? null : _load,
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openCreateDialog,
        icon: const Icon(Icons.local_fire_department_outlined),
        label: const Text('New Streak'),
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
              : _streaks.isEmpty
                  ? const Center(
                      child: Text(
                        'No savings streaks yet. Tap + New Streak to build a consistent saving habit.',
                        textAlign: TextAlign.center,
                      ),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(PiggySpacing.md),
                      itemCount: _streaks.length,
                      itemBuilder: (ctx, idx) {
                        final st = _streaks[idx];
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
                                      child: Text(st.name,
                                          style: Theme.of(ctx)
                                              .textTheme
                                              .titleMedium),
                                    ),
                                    Chip(
                                      label: Text('${st.currentStreak} 🔥'),
                                      backgroundColor: PiggyColors.income
                                          .withValues(alpha: 0.15),
                                    ),
                                  ],
                                ),
                                Text(
                                  '${st.cadence} • Min ₹${st.minAmount} • Longest: ${st.longestStreak}',
                                  style: Theme.of(ctx).textTheme.bodySmall,
                                ),
                                const SizedBox(height: PiggySpacing.xs),
                                Text(
                                  'Current period: ₹${st.currentPeriodAmount} (Remaining: ₹${st.currentPeriodRemaining}) • Deadline: ${st.nextDeadline}',
                                ),
                                if (st.status == 'ACTIVE' ||
                                    st.status == 'PAUSED') ...[
                                  const SizedBox(height: PiggySpacing.sm),
                                  Row(
                                    children: [
                                      if (st.status == 'ACTIVE')
                                        OutlinedButton(
                                          onPressed: () async {
                                            await _api.pauseStreak(st.id);
                                            await _load();
                                          },
                                          child: const Text('Pause'),
                                        )
                                      else
                                        OutlinedButton(
                                          onPressed: () async {
                                            await _api.resumeStreak(st.id);
                                            await _load();
                                          },
                                          child: const Text('Resume'),
                                        ),
                                      const SizedBox(width: PiggySpacing.sm),
                                      TextButton(
                                        onPressed: () async {
                                          await _api.endStreak(st.id);
                                          await _load();
                                        },
                                        child: const Text('End'),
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


