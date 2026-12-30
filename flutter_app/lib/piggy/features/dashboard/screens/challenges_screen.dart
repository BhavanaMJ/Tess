import 'package:tess/piggy/data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class ChallengesScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const ChallengesScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<ChallengesScreen> createState() => _ChallengesScreenState();
}

class _ChallengesScreenState extends State<ChallengesScreen> {
  late final PiggyApiService _api;
  List<ChallengeModel> _challenges = [];
  List<ChallengeCatalogItemModel> _catalog = [];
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
      final results = await Future.wait([
        _api.listChallenges(),
        _api.getChallengesCatalog(),
      ]);
      if (!mounted) return;
      setState(() {
        _challenges = results[0] as List<ChallengeModel>;
        _catalog = results[1] as List<ChallengeCatalogItemModel>;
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

  Future<void> _startFromCatalog(ChallengeCatalogItemModel item) async {
    final now = DateTime.now();
    final end = now.add(Duration(days: item.suggestedDays));
    await _api.createChallenge(
      templateKey: item.templateKey,
      title: item.title,
      description: item.description,
      challengeType: item.challengeType,
      targetAmount: item.suggestedTargetAmount,
      category: item.category,
      startDate: now.toIso8601String().split('T').first,
      endDate: end.toIso8601String().split('T').first,
    );
    await _load();
  }

  Future<void> _confirmAbandon(ChallengeModel ch) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Abandon Challenge?'),
        content: Text('Are you sure you want to abandon "${ch.title}"?'),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: const Text('Keep Going')),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Abandon'),
          ),
        ],
      ),
    );
    if (ok == true) {
      await _api.abandonChallenge(ch.id);
      await _load();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Challenges'),
        actions: [
          IconButton(
            tooltip: 'Refresh Progress',
            icon: const Icon(Icons.refresh),
            onPressed: _loading ? null : _load,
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
              : ListView(
                  padding: const EdgeInsets.all(PiggySpacing.md),
                  children: [
                    if (_challenges.isNotEmpty) ...[
                      Text('Your Challenges',
                          style: Theme.of(context).textTheme.titleMedium),
                      const SizedBox(height: PiggySpacing.sm),
                      ..._challenges.map((ch) {
                        final pct =
                            (double.tryParse(ch.progressPct) ?? 0.0) / 100.0;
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
                                      child: Text(ch.title,
                                          style: Theme.of(context)
                                              .textTheme
                                              .titleMedium),
                                    ),
                                    Chip(label: Text(ch.status)),
                                  ],
                                ),
                                const SizedBox(height: PiggySpacing.xs),
                                LinearProgressIndicator(
                                  value: pct.clamp(0.0, 1.0),
                                  color: PiggyColors.income,
                                ),
                                const SizedBox(height: PiggySpacing.xs),
                                Text(
                                    '₹${ch.currentValue} / ₹${ch.targetAmount} (${ch.progressPct}%) • ${ch.daysRemaining}d left'),
                                if (ch.status == 'ACTIVE' ||
                                    ch.status == 'PAUSED') ...[
                                  const SizedBox(height: PiggySpacing.sm),
                                  Row(
                                    children: [
                                      if (ch.status == 'ACTIVE')
                                        OutlinedButton(
                                          onPressed: () async {
                                            await _api.pauseChallenge(ch.id);
                                            await _load();
                                          },
                                          child: const Text('Pause'),
                                        )
                                      else
                                        OutlinedButton(
                                          onPressed: () async {
                                            await _api.resumeChallenge(ch.id);
                                            await _load();
                                          },
                                          child: const Text('Resume'),
                                        ),
                                      const SizedBox(width: PiggySpacing.sm),
                                      TextButton(
                                        onPressed: () => _confirmAbandon(ch),
                                        child: const Text('Abandon'),
                                      ),
                                    ],
                                  ),
                                ],
                              ],
                            ),
                          ),
                        );
                      }),
                      const SizedBox(height: PiggySpacing.md),
                    ],
                    Text('Discover Challenges',
                        style: Theme.of(context).textTheme.titleMedium),
                    const SizedBox(height: PiggySpacing.sm),
                    ..._catalog.map(
                      (item) => Card(
                        margin: const EdgeInsets.only(bottom: PiggySpacing.sm),
                        child: ListTile(
                          title: Text(item.title),
                          subtitle: Text(item.description),
                          trailing: ElevatedButton(
                            onPressed: () => _startFromCatalog(item),
                            child: const Text('Start'),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
    );
  }
}


