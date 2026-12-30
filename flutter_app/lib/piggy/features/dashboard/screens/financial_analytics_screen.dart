import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_health_score_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_journal_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/what_if_simulator_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_intelligence_screen.dart';
import 'package:flutter/services.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/csv_saver.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../controllers/piggy_dashboard_controller.dart';
import '../../../data/local/piggy_local_analytics_repository.dart';
import '../models/dashboard_models.dart';
import '../services/piggy_api_service.dart';

class FinancialAnalyticsScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const FinancialAnalyticsScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<FinancialAnalyticsScreen> createState() => _FinancialAnalyticsScreenState();
}

class _FinancialAnalyticsScreenState extends State<FinancialAnalyticsScreen> {
  late final PiggyApiService _api;
  PiggyLocalAnalyticsRepository? get _local {
    final ledger=widget.controller.localRepository;
    return ledger==null?null:PiggyLocalAnalyticsRepository(ledger.dataSource);
  }
  String _period = 'this_month';
  String? _customStart;
  String? _customEnd;
  int _requestSeq = 0; // Stale-request protection
  AnalyticsOverviewModel? _data;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _api = widget.apiService ?? PiggyApiService();
    _load();
  }

  Future<void> _load() async {
    final seq = ++_requestSeq;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final ov = await (_local?.getAnalyticsOverview(period:_period,startDate:_customStart,endDate:_customEnd) ?? _api.getAnalyticsOverview(
        period: _period,
        startDate: _customStart,
        endDate: _customEnd,
      ));
      if (mounted && seq == _requestSeq) {
        setState(() => _data = ov);
      }
    } catch (e) {
      if (mounted && seq == _requestSeq) {
        setState(() => _error = e.toString());
      }
    } finally {
      if (mounted && seq == _requestSeq) {
        setState(() => _loading = false);
      }
    }
  }

  Future<void> _pickCustomRange() async {
    final picked = await showDateRangePicker(
      context: context,
      firstDate: DateTime(2020),
      lastDate: DateTime(2035),
    );
    if (picked != null) {
      setState(() {
        _period = 'custom';
        _customStart = picked.start.toIso8601String().split('T').first;
        _customEnd = picked.end.toIso8601String().split('T').first;
      });
      await _load();
    }
  }

  Future<void> _exportCsv() async {
    try {
      final csvText = await (_local?.exportAnalyticsCsv(period:_period,startDate:_customStart,endDate:_customEnd) ?? _api.exportAnalyticsCsv(
        period: _period,
        startDate: _customStart,
        endDate: _customEnd,
      ));
      final today = DateTime.now().toIso8601String().split('T').first;
      await saveCsvFile('piggy_analytics_$today.csv', csvText);
      await Clipboard.setData(ClipboardData(text: csvText));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Analytics CSV exported & copied to clipboard.')),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Export failed: $e')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Financial Analytics'),
        actions: [
          IconButton(
            tooltip: 'Financial Journal',
            icon: const Icon(Icons.menu_book_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => FinancialJournalScreen(
                  controller: widget.controller,
                  apiService: _api,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'What-if Simulator',
            icon: const Icon(Icons.science_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => WhatIfSimulatorScreen(
                  controller: widget.controller,
                  apiService: _api,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Financial Health Score',
            icon: const Icon(Icons.health_and_safety_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => FinancialHealthScoreScreen(
                  controller: widget.controller,
                  apiService: _api,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Financial Intelligence',
            icon: const Icon(Icons.auto_awesome_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => FinancialIntelligenceScreen(
                  controller: widget.controller,
                  apiService: _api,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Export CSV',
            icon: const Icon(Icons.download_rounded),
            onPressed: _exportCsv,
          ),
        ],
      ),
      body: Column(
        children: [
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: PiggySpacing.lg, vertical: PiggySpacing.xs),
            child: Row(
              children: [
                for (final p in const [
                  ('this_month', 'This Month'),
                  ('last_month', 'Last Month'),
                  ('last_3_months', '3 Months'),
                  ('last_6_months', '6 Months'),
                  ('this_year', 'This Year'),
                ])
                  Padding(
                    padding: const EdgeInsets.only(right: PiggySpacing.sm),
                    child: ChoiceChip(
                      label: Text(p.$2),
                      selected: _period == p.$1,
                      onSelected: (_) {
                        setState(() {
                          _period = p.$1;
                          _customStart = null;
                          _customEnd = null;
                        });
                        _load();
                      },
                      selectedColor: PiggyColors.blushPink.withValues(alpha: 0.45),
                    ),
                  ),
                ActionChip(
                  avatar: const Icon(Icons.date_range_rounded, size: 16),
                  label: Text(_period == 'custom' && _customStart != null
                      ? '$_customStart → $_customEnd'
                      : 'Custom'),
                  onPressed: _pickCustomRange,
                ),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? PiggyErrorState(message: _error!, onRetry: _load)
                    : _data == null
                        ? const PiggyEmptyState(
                            icon: Icons.analytics_outlined,
                            title: 'No analytics data',
                            message: 'Add transactions to see your financial analytics.',
                          )
                        : RefreshIndicator(
                            onRefresh: _load,
                            child: ListView(
                              padding: const EdgeInsets.all(PiggySpacing.lg),
                              children: [
                                Text(
                                  '${PiggyFormatter.formatIsoDate(_data!.startDate)} – ${PiggyFormatter.formatIsoDate(_data!.endDate)} (${_data!.aggregation})',
                                  style: PiggyTypography.caption(secondary),
                                ),
                                const SizedBox(height: PiggySpacing.md),
                                Row(
                                  children: [
                                    Expanded(
                                      child: _MetricCard(
                                        label: 'Income',
                                        value: PiggyFormatter.formatInr(_data!.summary.totalIncome, showDecimals: false),
                                        color: PiggyColors.income,
                                      ),
                                    ),
                                    const SizedBox(width: PiggySpacing.md),
                                    Expanded(
                                      child: _MetricCard(
                                        label: 'Expenses',
                                        value: PiggyFormatter.formatInr(_data!.summary.totalExpenses, showDecimals: false),
                                        color: PiggyColors.expenses,
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: PiggySpacing.md),
                                Row(
                                  children: [
                                    Expanded(
                                      child: _MetricCard(
                                        label: 'Net Savings',
                                        value: PiggyFormatter.formatInr(_data!.summary.netSavings, showDecimals: false),
                                        color: PiggyColors.information,
                                      ),
                                    ),
                                    const SizedBox(width: PiggySpacing.md),
                                    Expanded(
                                      child: _MetricCard(
                                        label: 'Savings Rate',
                                        value: _data!.summary.savingsRate != null
                                            ? PiggyFormatter.formatPercentage(_data!.summary.savingsRate!)
                                            : 'N/A',
                                        color: PiggyColors.coralPink,
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: PiggySpacing.lg),
                                PiggyCard(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Text('Category Breakdown', style: PiggyTypography.title(primary)),
                                      const SizedBox(height: PiggySpacing.sm),
                                      if (_data!.categories.isEmpty)
                                        const PiggyEmptyState(
                                          icon: Icons.pie_chart_outline_rounded,
                                          title: 'No expenses in this period',
                                          message: 'Category breakdown will appear here when expenses are recorded.',
                                        )
                                      else
                                        ..._data!.categories.map((c) => Padding(
                                              padding: const EdgeInsets.only(bottom: PiggySpacing.sm),
                                              child: Column(
                                                crossAxisAlignment: CrossAxisAlignment.start,
                                                children: [
                                                  Row(
                                                    children: [
                                                      Expanded(
                                                        child: Text(c.category, style: PiggyTypography.body(primary, weight: FontWeight.w600)),
                                                      ),
                                                      Text(
                                                        '${PiggyFormatter.formatInr(c.amount, showDecimals: false)} (${PiggyFormatter.formatPercentage(c.sharePct)})',
                                                        style: PiggyTypography.monoAmount(primary, fontSize: 12),
                                                      ),
                                                    ],
                                                  ),
                                                  const SizedBox(height: 4),
                                                  ClipRRect(
                                                    borderRadius: BorderRadius.circular(PiggyRadius.pill),
                                                    child: LinearProgressIndicator(
                                                      value: c.shareFraction,
                                                      minHeight: 6,
                                                      backgroundColor: PiggyColors.borderOf(context),
                                                      valueColor: const AlwaysStoppedAnimation<Color>(PiggyColors.coralPink),
                                                    ),
                                                  ),
                                                ],
                                              ),
                                            )),
                                    ],
                                  ),
                                ),
                                if (_data!.topExpenses.isNotEmpty) ...[
                                  const SizedBox(height: PiggySpacing.lg),
                                  PiggyCard(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text('Largest Expenses', style: PiggyTypography.title(primary)),
                                        const SizedBox(height: PiggySpacing.sm),
                                        ..._data!.topExpenses.map((tx) => ListTile(
                                              contentPadding: EdgeInsets.zero,
                                              title: Text(tx.title, style: PiggyTypography.body(primary, weight: FontWeight.w600)),
                                              subtitle: Text('${tx.category} · ${PiggyFormatter.formatIsoDate(tx.transactionDate)}', style: PiggyTypography.caption(secondary)),
                                              trailing: Text(PiggyFormatter.formatInr(tx.amount), style: PiggyTypography.monoAmount(PiggyColors.expenses, fontSize: 13)),
                                            )),
                                      ],
                                    ),
                                  ),
                                ],
                                if (_data!.insights.isNotEmpty) ...[
                                  const SizedBox(height: PiggySpacing.lg),
                                  PiggyCard(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text('Insights', style: PiggyTypography.title(primary)),
                                        const SizedBox(height: PiggySpacing.sm),
                                        ..._data!.insights.map((ins) => Padding(
                                              padding: const EdgeInsets.only(bottom: PiggySpacing.xs),
                                              child: Text('• ${ins.title}: ${ins.description}', style: PiggyTypography.body(secondary)),
                                            )),
                                      ],
                                    ),
                                  ),
                                ],
                              ],
                            ),
                          ),
          ),
        ],
      ),
    );
  }
}

class _MetricCard extends StatelessWidget {
  final String label;
  final String value;
  final Color color;

  const _MetricCard({required this.label, required this.value, required this.color});

  @override
  Widget build(BuildContext context) {
    return PiggyCard(
      padding: const EdgeInsets.all(PiggySpacing.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: PiggyTypography.caption(PiggyColors.secondaryTextOf(context))),
          const SizedBox(height: 4),
          Text(value, style: PiggyTypography.monoAmount(color, fontSize: 16, weight: FontWeight.w700)),
        ],
      ),
    );
  }
}

