import '../../../data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class EmergencyFundScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const EmergencyFundScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<EmergencyFundScreen> createState() => _EmergencyFundScreenState();
}

class _EmergencyFundScreenState extends State<EmergencyFundScreen> {
  late final PiggyApiService _api;
  EmergencyFundModel? _fund;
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
      final f = await _api.getEmergencyFund();
      if (!mounted) return;
      setState(() {
        _fund = f;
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

  Future<void> _openSetupDialog() async {
    final nameCtrl =
        TextEditingController(text: _fund?.name ?? 'Emergency Fund');
    final essCtrl = TextEditingController(
      text: _fund?.isConfigured == true
          ? _fund!.monthlyEssentialExpenses
          : '15000',
    );
    int months = _fund?.targetCoverageMonths ?? 6;
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Configure Emergency Fund'),
          content: Form(
            key: formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextFormField(
                  controller: nameCtrl,
                  decoration: const InputDecoration(labelText: 'Fund Name'),
                  validator: (v) =>
                      (v == null || v.trim().isEmpty) ? 'Enter a name' : null,
                ),
                const SizedBox(height: PiggySpacing.sm),
                TextFormField(
                  controller: essCtrl,
                  keyboardType:
                      const TextInputType.numberWithOptions(decimal: true),
                  decoration: const InputDecoration(
                      labelText: 'Monthly Essential Expenses (₹)'),
                  validator: (v) {
                    final val = double.tryParse((v ?? '').trim());
                    return (val == null || val < 0)
                        ? 'Enter valid amount'
                        : null;
                  },
                ),
                const SizedBox(height: PiggySpacing.sm),
                DropdownButtonFormField<int>(
                  initialValue: months,
                  decoration:
                      const InputDecoration(labelText: 'Coverage Target'),
                  items: const [
                    DropdownMenuItem(value: 3, child: Text('3 Months')),
                    DropdownMenuItem(value: 6, child: Text('6 Months')),
                    DropdownMenuItem(value: 12, child: Text('12 Months')),
                  ],
                  onChanged: (v) => setDialogState(() => months = v ?? 6),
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
                final updated = await _api.setupEmergencyFund(
                  name: nameCtrl.text.trim(),
                  targetCoverageMonths: months,
                  monthlyEssentialExpenses: essCtrl.text.trim(),
                );
                if (!mounted) return;
                setState(() => _fund = updated);
                if (ctx.mounted) Navigator.pop(ctx);
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _openContributeDialog() async {
    final amtCtrl = TextEditingController();
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Contribute to Emergency Fund'),
        content: TextField(
          controller: amtCtrl,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          decoration: const InputDecoration(labelText: 'Amount (₹)'),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              final updated = await _api.contributeEmergencyFund(
                amount: amtCtrl.text.trim(),
              );
              if (!mounted) return;
              setState(() => _fund = updated);
              if (ctx.mounted) Navigator.pop(ctx);
            },
            child: const Text('Contribute'),
          ),
        ],
      ),
    );
  }

  Future<void> _openWithdrawDialog() async {
    final amtCtrl = TextEditingController();
    String reason = 'Medical emergency';
    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Emergency Withdrawal'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: amtCtrl,
                keyboardType:
                    const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Amount (₹)'),
              ),
              const SizedBox(height: PiggySpacing.sm),
              DropdownButtonFormField<String>(
                initialValue: reason,
                decoration: const InputDecoration(labelText: 'Emergency Reason'),
                items: const [
                  DropdownMenuItem(
                      value: 'Medical emergency',
                      child: Text('Medical emergency')),
                  DropdownMenuItem(
                      value: 'Job loss / income disruption',
                      child: Text('Job loss / income disruption')),
                  DropdownMenuItem(
                      value: 'Essential home repair',
                      child: Text('Essential home repair')),
                  DropdownMenuItem(
                      value: 'Other emergency', child: Text('Other emergency')),
                ],
                onChanged: (v) =>
                    setDialogState(() => reason = v ?? 'Medical emergency'),
              ),
            ],
          ),
          actions: [
            TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                final updated = await _api.withdrawEmergencyFund(
                  amount: amtCtrl.text.trim(),
                  reason: reason,
                );
                if (!mounted) return;
                setState(() => _fund = updated);
                if (ctx.mounted) Navigator.pop(ctx);
              },
              child: const Text('Confirm Withdrawal'),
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
        title: const Text('Emergency Fund'),
        actions: [
          IconButton(
            tooltip: 'Configure',
            icon: const Icon(Icons.tune),
            onPressed: _openSetupDialog,
          ),
        ],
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
              : _fund == null || !_fund!.isConfigured
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(PiggySpacing.lg),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Text(
                              'No emergency fund configured yet. Set your monthly essential expenses and target coverage.',
                              textAlign: TextAlign.center,
                            ),
                            const SizedBox(height: PiggySpacing.md),
                            ElevatedButton(
                              onPressed: _openSetupDialog,
                              child: const Text('Set Up Emergency Fund'),
                            ),
                          ],
                        ),
                      ),
                    )
                  : ListView(
                      padding: const EdgeInsets.all(PiggySpacing.md),
                      children: [
                        Card(
                          child: Padding(
                            padding: const EdgeInsets.all(PiggySpacing.lg),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(_fund!.name,
                                    style:
                                        Theme.of(context).textTheme.titleLarge),
                                const SizedBox(height: PiggySpacing.sm),
                                Text(
                                  '₹${_fund!.currentBalance} / ₹${_fund!.targetAmount} (${_fund!.progressPct}%)',
                                  style: Theme.of(context)
                                      .textTheme
                                      .headlineSmall,
                                ),
                                const SizedBox(height: PiggySpacing.xs),
                                LinearProgressIndicator(
                                  value: ((double.tryParse(_fund!.progressPct) ??
                                              0.0) /
                                          100.0)
                                      .clamp(0.0, 1.0),
                                  color: PiggyColors.income,
                                ),
                                const SizedBox(height: PiggySpacing.sm),
                                Text(
                                  'Coverage: ${_fund!.coverageMonths ?? 'N/A'} / ${_fund!.targetCoverageMonths} months • Essential: ₹${_fund!.monthlyEssentialExpenses}/mo',
                                ),
                                const SizedBox(height: PiggySpacing.xs),
                                Text(_fund!.recommendation,
                                    style:
                                        Theme.of(context).textTheme.bodySmall),
                                const SizedBox(height: PiggySpacing.md),
                                Row(
                                  children: [
                                    ElevatedButton(
                                      onPressed: _openContributeDialog,
                                      child: const Text('Contribute'),
                                    ),
                                    const SizedBox(width: PiggySpacing.sm),
                                    OutlinedButton(
                                      onPressed: _openWithdrawDialog,
                                      child: const Text('Withdraw'),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ),
                        if (_fund!.recentActivities.isNotEmpty) ...[
                          const SizedBox(height: PiggySpacing.md),
                          Text('Recent Activity',
                              style: Theme.of(context).textTheme.titleMedium),
                          const SizedBox(height: PiggySpacing.sm),
                          ..._fund!.recentActivities.map(
                            (a) => Card(
                              margin: const EdgeInsets.only(
                                  bottom: PiggySpacing.xs),
                              child: ListTile(
                                title: Text(
                                    '${a.activityType} • ₹${a.amount}${a.isReversed ? ' (Reversed)' : ''}'),
                                subtitle: Text(a.reason ?? a.activityDate),
                              ),
                            ),
                          ),
                        ],
                      ],
                    ),
    );
  }
}


