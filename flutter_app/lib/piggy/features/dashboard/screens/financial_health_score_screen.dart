import 'package:tess/piggy/data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class FinancialHealthScoreScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const FinancialHealthScoreScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<FinancialHealthScoreScreen> createState() =>
      _FinancialHealthScoreScreenState();
}

class _FinancialHealthScoreScreenState
    extends State<FinancialHealthScoreScreen> {
  late final PiggyApiService _api;
  HealthScoreModel? _score;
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

  Future<void> _load({bool refresh = false}) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = refresh
          ? await _api.refreshHealthScore()
          : await _api.getHealthScore();
      if (!mounted) return;
      setState(() {
        _score = res;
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

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Financial Health Score'),
        actions: [
          IconButton(
            tooltip: 'Refresh Score',
            icon: const Icon(Icons.refresh),
            onPressed: _loading ? null : () => _load(refresh: true),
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
              : _score == null
                  ? const SizedBox.shrink()
                  : ListView(
                      padding: const EdgeInsets.all(PiggySpacing.md),
                      children: [
                        Card(
                          child: Padding(
                            padding: const EdgeInsets.all(PiggySpacing.lg),
                            child: Column(
                              children: [
                                Text(
                                  '${_score!.overallScore} / 100',
                                  style: Theme.of(context)
                                      .textTheme
                                      .headlineLarge,
                                ),
                                const SizedBox(height: PiggySpacing.xs),
                                Chip(
                                  label: Text(_score!.band),
                                  backgroundColor: PiggyColors.income
                                      .withValues(alpha: 0.15),
                                ),
                                const SizedBox(height: PiggySpacing.xs),
                                Text(
                                  '${_score!.isProvisional ? 'Provisional' : 'Complete'} • Coverage: ${_score!.dataCoveragePct}% (${_score!.confidenceLevel})',
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                              ],
                            ),
                          ),
                        ),
                        const SizedBox(height: PiggySpacing.md),
                        Text('Dimensions',
                            style: Theme.of(context).textTheme.titleMedium),
                        const SizedBox(height: PiggySpacing.sm),
                        ..._score!.dimensions.map(
                          (d) => Card(
                            margin:
                                const EdgeInsets.only(bottom: PiggySpacing.sm),
                            child: ListTile(
                              title: Text(
                                  '${d.name} (${d.effectiveWeightPct}% weight)'),
                              subtitle: Text(d.reason),
                              trailing: Text(
                                d.available && d.score != null
                                    ? '${d.score}'
                                    : 'N/A',
                                style:
                                    Theme.of(context).textTheme.titleMedium,
                              ),
                            ),
                          ),
                        ),
                        if (_score!.recommendations.isNotEmpty) ...[
                          const SizedBox(height: PiggySpacing.md),
                          Text('Recommendations',
                              style: Theme.of(context).textTheme.titleMedium),
                          const SizedBox(height: PiggySpacing.sm),
                          ..._score!.recommendations.map(
                            (r) => Card(
                              margin: const EdgeInsets.only(
                                  bottom: PiggySpacing.xs),
                              child: ListTile(
                                leading: const Icon(Icons.lightbulb_outline),
                                title: Text(r),
                              ),
                            ),
                          ),
                        ],
                        const SizedBox(height: PiggySpacing.md),
                        Text(
                          _score!.disclaimer,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
    );
  }
}


