import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_button.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../controllers/piggy_dashboard_controller.dart';
import '../../../data/local/piggy_local_recurring_repository.dart';
import '../models/dashboard_models.dart';
import '../services/piggy_api_service.dart';

class RecurringTransactionsScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const RecurringTransactionsScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<RecurringTransactionsScreen> createState() => _RecurringTransactionsScreenState();
}

class _RecurringTransactionsScreenState extends State<RecurringTransactionsScreen> {
  late final PiggyApiService _api;
  PiggyLocalRecurringRepository? get _local {
    final ledger=widget.controller.localRepository;
    return ledger==null?null:PiggyLocalRecurringRepository(ledger.dataSource);
  }
  List<RecurringScheduleModel> _schedules = [];
  List<RecurringOccurrenceModel> _pending = [];
  bool _loading = true;
  bool _submitting = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _api = widget.apiService ?? PiggyApiService();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final scheds = await (_local?.listRecurringSchedules() ?? _api.listRecurringSchedules());
      final pend = await (_local?.listRecurringOccurrences(status: 'PENDING_APPROVAL') ?? _api.listRecurringOccurrences(status: 'PENDING_APPROVAL'));
      if (mounted) {
        setState(() {
          _schedules = scheds;
          _pending = pend;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _showCreateDialog() async {
    final titleCtrl = TextEditingController();
    final amtCtrl = TextEditingController();
    String txType = 'EXPENSE';
    String category = 'Subscriptions';
    String frequency = 'MONTHLY';
    String postingMode = 'REQUIRE_CONFIRMATION';
    DateTime startDate = DateTime.now();
    final formKey = GlobalKey<FormState>();

    const expenseCategories = [
      'Subscriptions',
      'Food & Dining',
      'Groceries',
      'Transportation',
      'Shopping',
      'Bills & Utilities',
      'Rent',
      'Healthcare',
      'Education',
      'Entertainment',
      'Other',
    ];
    const incomeCategories = [
      'Salary',
      'Freelance',
      'Business',
      'Interest',
      'Refund',
      'Gift',
      'Other Income',
    ];

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('New Recurring Schedule'),
          content: Form(
            key: formKey,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  SegmentedButton<String>(
                    segments: const [
                      ButtonSegment(value: 'INCOME', label: Text('Income')),
                      ButtonSegment(value: 'EXPENSE', label: Text('Expense')),
                    ],
                    selected: {txType},
                    onSelectionChanged: (s) => setDialogState(() {
                      txType = s.first;
                      category = txType == 'INCOME' ? 'Salary' : 'Subscriptions';
                    }),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  TextFormField(
                    controller: titleCtrl,
                    decoration: const InputDecoration(labelText: 'Title'),
                    validator: (v) => (v == null || v.trim().isEmpty) ? 'Enter a title' : null,
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  TextFormField(
                    controller: amtCtrl,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(labelText: 'Amount (INR ₹)'),
                    validator: (v) {
                      final val = double.tryParse((v ?? '').trim());
                      return (val == null || val <= 0) ? 'Enter amount > 0' : null;
                    },
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<String>(
                    initialValue: category,
                    decoration: const InputDecoration(labelText: 'Category'),
                    items: (txType == 'INCOME' ? incomeCategories : expenseCategories)
                        .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                        .toList(),
                    onChanged: (v) => setDialogState(() => category = v ?? category),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<String>(
                    initialValue: frequency,
                    decoration: const InputDecoration(labelText: 'Frequency'),
                    items: const [
                      DropdownMenuItem(value: 'DAILY', child: Text('Daily')),
                      DropdownMenuItem(value: 'WEEKLY', child: Text('Weekly')),
                      DropdownMenuItem(value: 'BIWEEKLY', child: Text('Every 2 Weeks')),
                      DropdownMenuItem(value: 'MONTHLY', child: Text('Monthly')),
                      DropdownMenuItem(value: 'QUARTERLY', child: Text('Quarterly')),
                      DropdownMenuItem(value: 'YEARLY', child: Text('Yearly')),
                    ],
                    onChanged: (v) => setDialogState(() => frequency = v ?? 'MONTHLY'),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  DropdownButtonFormField<String>(
                    initialValue: postingMode,
                    decoration: const InputDecoration(labelText: 'Posting Mode'),
                    items: const [
                      DropdownMenuItem(
                        value: 'REQUIRE_CONFIRMATION',
                        child: Text('Require Confirmation (Recommended)'),
                      ),
                      DropdownMenuItem(
                        value: 'AUTOMATIC',
                        child: Text('Automatic Recording (Piggy only)'),
                      ),
                    ],
                    onChanged: (v) => setDialogState(() => postingMode = v ?? 'REQUIRE_CONFIRMATION'),
                  ),
                  const SizedBox(height: PiggySpacing.sm),
                  ListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Start Date'),
                    subtitle: Text(startDate.toIso8601String().split('T').first),
                    trailing: const Icon(Icons.calendar_today_outlined, size: 20),
                    onTap: () async {
                      final picked = await showDatePicker(
                        context: ctx,
                        initialDate: startDate,
                        firstDate: DateTime(2020),
                        lastDate: DateTime(2035),
                      );
                      if (picked != null) {
                        setDialogState(() => startDate = picked);
                      }
                    },
                  ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                if (!(formKey.currentState?.validate() ?? false)) return;
                final startStr = startDate.toIso8601String().split('T').first;
                await (_local?.createRecurringSchedule(title:titleCtrl.text.trim(),transactionType:txType,amount:amtCtrl.text.trim(),category:category,frequency:frequency,startDate:startStr,postingMode:postingMode) ?? _api.createRecurringSchedule(
                  title: titleCtrl.text.trim(),
                  transactionType: txType,
                  amount: amtCtrl.text.trim(),
                  category: category,
                  frequency: frequency,
                  startDate: startStr,
                  postingMode: postingMode,
                ));
                if (ctx.mounted) Navigator.pop(ctx);
                await _load();
              },
              child: const Text('Create'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Recurring Transactions'),
        actions: [
          IconButton(
            tooltip: 'Process Due',
            icon: const Icon(Icons.play_circle_outline_rounded),
            onPressed: _submitting
                ? null
                : () async {
                    setState(() => _submitting = true);
                    try {
                      await (_local?.processDueOccurrences() ?? _api.processDueOccurrences());
                      await widget.controller.loadDashboard(refresh: true);
                      await _load();
                    } finally {
                      if (mounted) setState(() => _submitting = false);
                    }
                  },
          ),
          IconButton(
            tooltip: 'New Schedule',
            icon: const Icon(Icons.add_rounded),
            onPressed: _showCreateDialog,
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? PiggyErrorState(message: _error!, onRetry: _load)
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(
                    padding: const EdgeInsets.all(PiggySpacing.lg),
                    children: [
                      if (_pending.isNotEmpty) ...[
                        Text('Pending Approvals', style: PiggyTypography.title(primary)),
                        const SizedBox(height: PiggySpacing.xs),
                        Text(
                          'Pending occurrences do not affect your balance or budget until approved.',
                          style: PiggyTypography.caption(secondary),
                        ),
                        const SizedBox(height: PiggySpacing.sm),
                        ..._pending.map((occ) => Padding(
                              padding: const EdgeInsets.only(bottom: PiggySpacing.sm),
                              child: PiggyCard(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Row(
                                      children: [
                                        Expanded(
                                          child: Text(
                                            occ.scheduleTitle ?? 'Recurring Item',
                                            style: PiggyTypography.body(primary, weight: FontWeight.w600),
                                          ),
                                        ),
                                        Text(
                                          PiggyFormatter.formatInr(occ.amount),
                                          style: PiggyTypography.monoAmount(
                                            occ.transactionType == 'INCOME' ? PiggyColors.income : PiggyColors.expenses,
                                            fontSize: 14,
                                          ),
                                        ),
                                      ],
                                    ),
                                    Text(
                                      'Due ${PiggyFormatter.formatIsoDate(occ.occurrenceDate)} · ${occ.category ?? ''}',
                                      style: PiggyTypography.caption(secondary),
                                    ),
                                    const SizedBox(height: PiggySpacing.sm),
                                    Row(
                                      children: [
                                        Expanded(
                                          child: PiggyButton(
                                            label: 'Approve & Post',
                                            variant: PiggyButtonVariant.income,
                                            isLoading: _submitting,
                                            onPressed: () async {
                                              setState(() => _submitting = true);
                                              try {
                                                await (_local?.approveOccurrence(occ.id) ?? _api.approveOccurrence(occ.id));
                                                await widget.controller.loadDashboard(refresh: true);
                                                await _load();
                                              } finally {
                                                if (mounted) setState(() => _submitting = false);
                                              }
                                            },
                                          ),
                                        ),
                                        const SizedBox(width: PiggySpacing.sm),
                                        PiggyButton(
                                          label: 'Skip',
                                          variant: PiggyButtonVariant.secondary,
                                          isLoading: _submitting,
                                          onPressed: () async {
                                            setState(() => _submitting = true);
                                            try {
                                              await (_local?.skipOccurrence(occ.id) ?? _api.skipOccurrence(occ.id));
                                              await _load();
                                            } finally {
                                              if (mounted) setState(() => _submitting = false);
                                            }
                                          },
                                        ),
                                      ],
                                    ),
                                  ],
                                ),
                              ),
                            )),
                        const SizedBox(height: PiggySpacing.lg),
                      ],
                      Text('Schedules', style: PiggyTypography.title(primary)),
                      const SizedBox(height: PiggySpacing.sm),
                      if (_schedules.isEmpty)
                        PiggyCard(
                          child: PiggyEmptyState(
                            icon: Icons.autorenew_rounded,
                            title: 'No recurring schedules yet',
                            message: 'Create a recurring income or expense schedule to track upcoming commitments.',
                            actionLabel: 'Create Schedule',
                            onAction: _showCreateDialog,
                          ),
                        )
                      else
                        ..._schedules.map((s) {
                          final isInc = s.transactionType == 'INCOME';
                          final color = isInc ? PiggyColors.income : PiggyColors.expenses;
                          return Padding(
                            padding: const EdgeInsets.only(bottom: PiggySpacing.sm),
                            child: PiggyCard(
                              child: Row(
                                children: [
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(s.title, style: PiggyTypography.body(primary, weight: FontWeight.w600)),
                                        Text(
                                          '${s.frequency} · Next: ${PiggyFormatter.formatIsoDate(s.nextOccurrenceDate)} · ${s.status}',
                                          style: PiggyTypography.caption(secondary),
                                        ),
                                      ],
                                    ),
                                  ),
                                  Text(
                                    '${isInc ? '+' : '-'}${PiggyFormatter.formatInr(s.amount)}',
                                    style: PiggyTypography.monoAmount(color, fontSize: 13),
                                  ),
                                  PopupMenuButton<String>(
                                    onSelected: (v) async {
                                      if (v == 'pause') await (_local?.pauseRecurringSchedule(s.id) ?? _api.pauseRecurringSchedule(s.id));
                                      if (v == 'resume') await (_local?.resumeRecurringSchedule(s.id) ?? _api.resumeRecurringSchedule(s.id));
                                      if (v == 'cancel') await (_local?.cancelRecurringSchedule(s.id) ?? _api.cancelRecurringSchedule(s.id));
                                      await _load();
                                    },
                                    itemBuilder: (_) => [
                                      if (s.status == 'ACTIVE')
                                        const PopupMenuItem(value: 'pause', child: Text('Pause')),
                                      if (s.status == 'PAUSED')
                                        const PopupMenuItem(value: 'resume', child: Text('Resume')),
                                      if (s.status != 'CANCELLED')
                                        const PopupMenuItem(value: 'cancel', child: Text('Cancel')),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          );
                        }),
                    ],
                  ),
                ),
    );
  }
}

