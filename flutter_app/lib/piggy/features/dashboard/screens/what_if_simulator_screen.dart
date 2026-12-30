import '../../../data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class WhatIfSimulatorScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const WhatIfSimulatorScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<WhatIfSimulatorScreen> createState() => _WhatIfSimulatorScreenState();
}

class _WhatIfSimulatorScreenState extends State<WhatIfSimulatorScreen> {
  late final PiggyApiService _api;
  List<SimulationModel> _sims = [];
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
      final list = await _api.listSimulations();
      if (!mounted) return;
      setState(() {
        _sims = list;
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
    final savCtrl = TextEditingController(text: '5000');
    final purchCtrl = TextEditingController(text: '0');
    String scenarioType = 'SAVINGS_PROJECTION';
    int duration = 12;
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('New What-if Simulation'),
          content: Form(
            key: formKey,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  TextFormField(
                    controller: nameCtrl,
                    decoration:
                        const InputDecoration(labelText: 'Scenario Name'),
                    validator: (v) => (v == null || v.trim().isEmpty)
                        ? 'Enter a name'
                        : null,
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<String>(
                    initialValue: scenarioType,
                    decoration:
                        const InputDecoration(labelText: 'Scenario Type'),
                    items: const [
                      DropdownMenuItem(
                          value: 'SAVINGS_PROJECTION',
                          child: Text('Monthly Savings')),
                      DropdownMenuItem(
                          value: 'PURCHASE_IMPACT',
                          child: Text('Purchase Impact')),
                      DropdownMenuItem(
                          value: 'INCOME_CHANGE', child: Text('Income Change')),
                      DropdownMenuItem(
                          value: 'EXPENSE_CHANGE',
                          child: Text('Expense Change')),
                      DropdownMenuItem(
                          value: 'COMBINED', child: Text('Combined')),
                    ],
                    onChanged: (v) => setDialogState(
                        () => scenarioType = v ?? 'SAVINGS_PROJECTION'),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<int>(
                    initialValue: duration,
                    decoration: const InputDecoration(labelText: 'Duration'),
                    items: const [
                      DropdownMenuItem(value: 3, child: Text('3 Months')),
                      DropdownMenuItem(value: 6, child: Text('6 Months')),
                      DropdownMenuItem(value: 12, child: Text('12 Months')),
                      DropdownMenuItem(value: 24, child: Text('24 Months')),
                    ],
                    onChanged: (v) =>
                        setDialogState(() => duration = v ?? 12),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  TextFormField(
                    controller: savCtrl,
                    keyboardType:
                        const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(
                        labelText: 'Monthly Savings Contribution (₹)'),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  TextFormField(
                    controller: purchCtrl,
                    keyboardType:
                        const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(
                        labelText: 'One-Time Purchase (₹)'),
                  ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                if (!(formKey.currentState?.validate() ?? false)) return;
                await _api.createSimulation(
                  name: nameCtrl.text.trim(),
                  scenarioType: scenarioType,
                  durationMonths: duration,
                  assumptions: {
                    'monthly_savings_contribution': savCtrl.text.trim(),
                    'one_time_purchase_amount': purchCtrl.text.trim(),
                  },
                );
                if (ctx.mounted) Navigator.pop(ctx);
                await _load();
              },
              child: const Text('Run Simulation'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('What-if Simulator')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openCreateDialog,
        icon: const Icon(Icons.science_outlined),
        label: const Text('New Simulation'),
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
              : _sims.isEmpty
                  ? const Center(
                      child: Padding(
                        padding: EdgeInsets.all(PiggySpacing.lg),
                        child: Text(
                          'No saved simulations yet. Tap + New Simulation to explore hypothetical scenarios safely.',
                          textAlign: TextAlign.center,
                        ),
                      ),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(PiggySpacing.md),
                      itemCount: _sims.length,
                      itemBuilder: (ctx, idx) {
                        final sim = _sims[idx];
                        return Card(
                          margin:
                              const EdgeInsets.only(bottom: PiggySpacing.sm),
                          child: ListTile(
                            leading: CircleAvatar(
                              backgroundColor:
                                  PiggyColors.lavender.withValues(alpha: 0.3),
                              child: const Icon(Icons.science_outlined),
                            ),
                            title: Row(
                              children: [
                                Expanded(child: Text(sim.name)),
                                const Chip(label: Text('HYPOTHETICAL')),
                              ],
                            ),
                            subtitle: Text(
                              '${sim.durationMonths}m • Projected Balance: ₹${sim.projectedFinalBalance} • Total Savings: ₹${sim.projectedTotalSavings}',
                            ),
                            trailing: IconButton(
                              tooltip: 'Delete',
                              icon: const Icon(Icons.delete_outline),
                              onPressed: sim.id == null
                                  ? null
                                  : () async {
                                      await _api.deleteSimulation(sim.id!);
                                      await _load();
                                    },
                            ),
                          ),
                        );
                      },
                    ),
    );
  }
}


