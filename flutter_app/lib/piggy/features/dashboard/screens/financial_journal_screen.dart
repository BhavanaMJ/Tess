import '../../../data/local/piggy_local_tools_service.dart';
import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class FinancialJournalScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const FinancialJournalScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<FinancialJournalScreen> createState() => _FinancialJournalScreenState();
}

class _FinancialJournalScreenState extends State<FinancialJournalScreen> {
  late final PiggyApiService _api;
  List<JournalEntryModel> _entries = [];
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
      final list = await _api.listJournalEntries();
      if (!mounted) return;
      setState(() {
        _entries = list;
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

  Future<void> _openCreateDialog({JournalEntryModel? existing}) async {
    final titleCtrl = TextEditingController(text: existing?.title ?? '');
    final bodyCtrl = TextEditingController(text: existing?.body ?? '');
    String entryType = existing?.entryType ?? 'DAILY_REFLECTION';
    String mood = existing?.mood ?? 'Confident';
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: Text(existing == null ? 'New Journal Entry' : 'Edit Journal Entry'),
          content: Form(
            key: formKey,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  TextFormField(
                    controller: titleCtrl,
                    decoration: const InputDecoration(labelText: 'Title'),
                    validator: (v) => (v == null || v.trim().isEmpty)
                        ? 'Enter a title'
                        : null,
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<String>(
                    initialValue: entryType,
                    decoration: const InputDecoration(labelText: 'Entry Type'),
                    items: const [
                      DropdownMenuItem(
                          value: 'DAILY_REFLECTION',
                          child: Text('Daily Reflection')),
                      DropdownMenuItem(
                          value: 'PURCHASE_REFLECTION',
                          child: Text('Purchase Reflection')),
                      DropdownMenuItem(
                          value: 'SAVINGS_REFLECTION',
                          child: Text('Savings Reflection')),
                      DropdownMenuItem(
                          value: 'MONTHLY_REVIEW',
                          child: Text('Monthly Review')),
                      DropdownMenuItem(
                          value: 'FINANCIAL_DECISION',
                          child: Text('Financial Decision')),
                      DropdownMenuItem(
                          value: 'FREE_FORM', child: Text('Free-form')),
                    ],
                    onChanged: (v) => setDialogState(
                        () => entryType = v ?? 'DAILY_REFLECTION'),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<String>(
                    initialValue: mood,
                    decoration: const InputDecoration(labelText: 'Mood'),
                    items: const [
                      DropdownMenuItem(
                          value: 'Confident', child: Text('Confident')),
                      DropdownMenuItem(value: 'Happy', child: Text('Happy')),
                      DropdownMenuItem(
                          value: 'Motivated', child: Text('Motivated')),
                      DropdownMenuItem(
                          value: 'Neutral', child: Text('Neutral')),
                      DropdownMenuItem(
                          value: 'Concerned', child: Text('Concerned')),
                    ],
                    onChanged: (v) =>
                        setDialogState(() => mood = v ?? 'Confident'),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  TextFormField(
                    controller: bodyCtrl,
                    maxLines: 4,
                    decoration:
                        const InputDecoration(labelText: 'Reflection'),
                    validator: (v) => (v == null || v.trim().isEmpty)
                        ? 'Write your reflection'
                        : null,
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
                if (existing == null) {
                  await _api.createJournalEntry(
                    title: titleCtrl.text.trim(),
                    body: bodyCtrl.text.trim(),
                    entryType: entryType,
                    mood: mood,
                  );
                } else {
                  await _api.updateJournalEntry(
                    existing.id,
                    title: titleCtrl.text.trim(),
                    body: bodyCtrl.text.trim(),
                    entryType: entryType,
                    mood: mood,
                  );
                }
                if (ctx.mounted) Navigator.pop(ctx);
                await _load();
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Financial Journal')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openCreateDialog,
        icon: const Icon(Icons.edit_note),
        label: const Text('New Entry'),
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
              : _entries.isEmpty
                  ? const Center(
                      child: Padding(
                        padding: EdgeInsets.all(PiggySpacing.lg),
                        child: Text(
                          'Your Financial Journal is empty. Tap + New Entry to record a private reflection.',
                          textAlign: TextAlign.center,
                        ),
                      ),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(PiggySpacing.md),
                      itemCount: _entries.length,
                      itemBuilder: (ctx, idx) {
                        final e = _entries[idx];
                        return Card(
                          margin:
                              const EdgeInsets.only(bottom: PiggySpacing.sm),
                          child: ListTile(
                            title: Text(e.title),
                            subtitle: Text(
                              '${e.entryDate}${e.mood != null ? ' • ${e.mood}' : ''}\n${e.body}',
                              maxLines: 3,
                              overflow: TextOverflow.ellipsis,
                            ),
                            trailing: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                IconButton(
                                  tooltip: 'Edit',
                                  icon: const Icon(Icons.edit_outlined),
                                  onPressed: () => _openCreateDialog(existing: e),
                                ),
                                IconButton(
                                  tooltip: 'Archive',
                                  icon: const Icon(Icons.archive_outlined),
                                  onPressed: () async {
                                    await _api.archiveJournalEntry(e.id);
                                    await _load();
                                  },
                                ),
                                IconButton(
                                  tooltip: 'Delete',
                                  icon: const Icon(Icons.delete_outline),
                                  onPressed: () async {
                                    final ok = await showDialog<bool>(
                                      context: context,
                                      builder: (ctx) => AlertDialog(
                                        title: const Text('Delete Entry?'),
                                        content: Text('Delete "${e.title}" permanently?'),
                                        actions: [
                                          TextButton(
                                            onPressed: () => Navigator.pop(ctx, false),
                                            child: const Text('Cancel'),
                                          ),
                                          ElevatedButton(
                                            onPressed: () => Navigator.pop(ctx, true),
                                            child: const Text('Delete'),
                                          ),
                                        ],
                                      ),
                                    );
                                    if (ok == true) {
                                      await _api.deleteJournalEntry(e.id);
                                      await _load();
                                    }
                                  },
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
    );
  }
}


