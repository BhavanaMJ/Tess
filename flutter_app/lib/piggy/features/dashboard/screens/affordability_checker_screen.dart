import '../../../data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class AffordabilityCheckerScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const AffordabilityCheckerScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<AffordabilityCheckerScreen> createState() =>
      _AffordabilityCheckerScreenState();
}

class _AffordabilityCheckerScreenState
    extends State<AffordabilityCheckerScreen> {
  late final PiggyApiService _api;
  final _formKey = GlobalKey<FormState>();
  final _nameCtrl = TextEditingController();
  final _priceCtrl = TextEditingController();
  final _recCtrl = TextEditingController(text: '0');
  int _installments = 1;
  AffordabilityAssessmentModel? _result;
  bool _loading = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _api = widget.controller.localRepository != null
        ? PiggyLocalToolsService(widget.controller.localRepository!)
        : widget.apiService ?? PiggyApiService();
  }

  Future<void> _assess() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await _api.assessPurchaseAffordability(
        purchaseName: _nameCtrl.text.trim(),
        purchasePrice: _priceCtrl.text.trim(),
        recurringMonthlyCost: _recCtrl.text.trim().isEmpty
            ? '0.00'
            : _recCtrl.text.trim(),
        installmentMonths: _installments,
      );
      if (!mounted) return;
      setState(() {
        _result = res;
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

  Color _outcomeColor(String outcome) {
    switch (outcome) {
      case 'COMFORTABLE':
        return PiggyColors.income;
      case 'AFFORDABLE_WITH_CAUTION':
        return PiggyColors.warning;
      case 'NOT_RECOMMENDED':
        return PiggyColors.expenses;
      default:
        return PiggyColors.information;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Affordability Checker')),
      body: ListView(
        padding: const EdgeInsets.all(PiggySpacing.md),
        children: [
          Form(
            key: _formKey,
            child: Column(
              children: [
                TextFormField(
                  controller: _nameCtrl,
                  decoration:
                      const InputDecoration(labelText: 'Purchase Name'),
                  validator: (v) =>
                      (v == null || v.trim().isEmpty) ? 'Enter a name' : null,
                ),
                const SizedBox(height: PiggySpacing.sm),
                TextFormField(
                  controller: _priceCtrl,
                  keyboardType:
                      const TextInputType.numberWithOptions(decimal: true),
                  decoration:
                      const InputDecoration(labelText: 'Purchase Price (₹)'),
                  validator: (v) {
                    final val = double.tryParse((v ?? '').trim());
                    return (val == null || val <= 0)
                        ? 'Enter price > 0'
                        : null;
                  },
                ),
                const SizedBox(height: PiggySpacing.sm),
                TextFormField(
                  controller: _recCtrl,
                  keyboardType:
                      const TextInputType.numberWithOptions(decimal: true),
                  decoration: const InputDecoration(
                      labelText: 'Monthly Ownership Cost (₹, optional)'),
                ),
                const SizedBox(height: PiggySpacing.sm),
                DropdownButtonFormField<int>(
                  initialValue: _installments,
                  decoration:
                      const InputDecoration(labelText: 'Payment Assumption'),
                  items: const [
                    DropdownMenuItem(value: 1, child: Text('Immediate (1x)')),
                    DropdownMenuItem(
                        value: 3, child: Text('3 Monthly Installments')),
                    DropdownMenuItem(
                        value: 6, child: Text('6 Monthly Installments')),
                    DropdownMenuItem(
                        value: 12, child: Text('12 Monthly Installments')),
                  ],
                  onChanged: (v) => setState(() => _installments = v ?? 1),
                ),
                const SizedBox(height: PiggySpacing.md),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: _loading ? null : _assess,
                    child: Text(_loading ? 'Assessing...' : 'Check Affordability'),
                  ),
                ),
              ],
            ),
          ),
          if (_error != null) ...[
            const SizedBox(height: PiggySpacing.md),
            Text(_error!, style: const TextStyle(color: PiggyColors.expenses)),
          ],
          if (_result != null) ...[
            const SizedBox(height: PiggySpacing.lg),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(PiggySpacing.md),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Chip(
                      label: Text(_result!.outcome.replaceAll('_', ' ')),
                      backgroundColor: _outcomeColor(_result!.outcome)
                          .withValues(alpha: 0.15),
                    ),
                    const SizedBox(height: PiggySpacing.sm),
                    Text(_result!.explanation),
                    const SizedBox(height: PiggySpacing.sm),
                    Text(
                      'Available: ₹${_result!.availableBalance} | Commitments: ₹${_result!.upcomingBillsTotal} | Projected Remaining: ₹${_result!.remainingProjectedBalance}',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: PiggySpacing.xs),
                    Text(_result!.limitations,
                        style: Theme.of(context).textTheme.bodySmall),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}


