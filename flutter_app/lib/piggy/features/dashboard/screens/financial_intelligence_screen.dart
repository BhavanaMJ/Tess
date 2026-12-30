import 'package:tess/piggy/data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';

class FinancialIntelligenceScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const FinancialIntelligenceScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<FinancialIntelligenceScreen> createState() =>
      _FinancialIntelligenceScreenState();
}

class _FinancialIntelligenceScreenState
    extends State<FinancialIntelligenceScreen> {
  late final PiggyApiService _api;
  IntelligenceOverviewModel? _overview;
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
          ? await _api.refreshIntelligenceInsights()
          : await _api.getIntelligenceOverview();
      if (!mounted) return;
      setState(() {
        _overview = res;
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

  Color _severityColor(String severity) {
    switch (severity) {
      case 'CRITICAL':
        return PiggyColors.expenses;
      case 'WARNING':
        return PiggyColors.warning;
      case 'POSITIVE':
        return PiggyColors.income;
      default:
        return PiggyColors.information;
    }
  }

  Future<void> _openDetail(IntelligenceInsightModel ins) async {
    await _api.markIntelligenceInsightRead(ins.id);
    if (!mounted) return;
    AIExplanationModel? aiExp;
    bool loadingAi = false;

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => Padding(
          padding: const EdgeInsets.all(PiggySpacing.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Chip(
                    label: Text(ins.severity),
                    backgroundColor:
                        _severityColor(ins.severity).withValues(alpha: 0.15),
                  ),
                  const SizedBox(width: PiggySpacing.sm),
                  Text(ins.periodLabel,
                      style: Theme.of(ctx).textTheme.bodySmall),
                ],
              ),
              const SizedBox(height: PiggySpacing.sm),
              Text(ins.title, style: Theme.of(ctx).textTheme.titleLarge),
              const SizedBox(height: PiggySpacing.sm),
              Text(ins.description),
              const SizedBox(height: PiggySpacing.md),
              Text('Suggested Action',
                  style: Theme.of(ctx).textTheme.titleSmall),
              const SizedBox(height: PiggySpacing.xs),
              Text(ins.recommendation),
              const SizedBox(height: PiggySpacing.md),
              if (aiExp != null) ...[
                Container(
                  padding: const EdgeInsets.all(PiggySpacing.sm),
                  decoration: BoxDecoration(
                    color: PiggyColors.lavender.withValues(alpha: 0.25),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        aiExp!.isAiGenerated
                            ? 'AI Explanation (${aiExp!.provider ?? 'local'})'
                            : 'Deterministic Summary',
                        style: Theme.of(ctx).textTheme.labelMedium,
                      ),
                      const SizedBox(height: 4),
                      Text(aiExp!.explanation),
                    ],
                  ),
                ),
                const SizedBox(height: PiggySpacing.md),
              ],
              Row(
                children: [
                  OutlinedButton.icon(
                    onPressed: loadingAi
                        ? null
                        : () async {
                            setSheetState(() => loadingAi = true);
                            try {
                              final exp =
                                  await _api.explainIntelligenceInsight(ins.id);
                              setSheetState(() {
                                aiExp = exp;
                                loadingAi = false;
                              });
                            } catch (_) {
                              setSheetState(() => loadingAi = false);
                            }
                          },
                    icon: const Icon(Icons.auto_awesome_outlined, size: 18),
                    label: Text(loadingAi ? 'Explaining...' : 'Explain Simply'),
                  ),
                  const Spacer(),
                  TextButton(
                    onPressed: () async {
                      await _api.dismissIntelligenceInsight(ins.id);
                      if (ctx.mounted) Navigator.pop(ctx);
                      await _load();
                    },
                    child: const Text('Dismiss'),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Financial Intelligence'),
        actions: [
          IconButton(
            tooltip: 'Refresh Insights',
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
                        onPressed: () => _load(),
                        child: const Text('Retry'),
                      ),
                    ],
                  ),
                )
              : _overview == null || !_overview!.hasSufficientData
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(PiggySpacing.lg),
                        child: Text(
                          _overview?.insufficientDataMessage ??
                              'Record transactions to unlock Financial Intelligence.',
                          textAlign: TextAlign.center,
                        ),
                      ),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(PiggySpacing.md),
                      itemCount: _overview!.insights.length,
                      itemBuilder: (ctx, idx) {
                        final ins = _overview!.insights[idx];
                        final color = _severityColor(ins.severity);
                        return Card(
                          margin: const EdgeInsets.only(bottom: PiggySpacing.sm),
                          child: ListTile(
                            leading: CircleAvatar(
                              backgroundColor: color.withValues(alpha: 0.15),
                              child: Icon(Icons.insights, color: color),
                            ),
                            title: Text(ins.title),
                            subtitle: Text(
                              ins.description,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                            ),
                            trailing: IconButton(
                              tooltip: 'Dismiss',
                              icon: const Icon(Icons.close, size: 18),
                              onPressed: () async {
                                await _api.dismissIntelligenceInsight(ins.id);
                                await _load();
                              },
                            ),
                            onTap: () => _openDetail(ins),
                          ),
                        );
                      },
                    ),
    );
  }
}

