import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../controllers/piggy_dashboard_controller.dart';
import '../../../data/local/piggy_local_calendar_repository.dart';
import '../models/dashboard_models.dart';
import '../services/piggy_api_service.dart';

class FinancialCalendarScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const FinancialCalendarScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<FinancialCalendarScreen> createState() => _FinancialCalendarScreenState();
}

class _FinancialCalendarScreenState extends State<FinancialCalendarScreen> {
  late final PiggyApiService _api;
  PiggyLocalCalendarRepository? get _local {
    final ledger = widget.controller.localRepository;
    return ledger == null ? null : PiggyLocalCalendarRepository(ledger.dataSource);
  }
  DateTime _focusedMonth = DateTime(DateTime.now().year, DateTime.now().month, 1);
  DateTime _selectedDate = DateTime(DateTime.now().year, DateTime.now().month, DateTime.now().day);
  bool _agendaView = false;
  final Set<String> _activeFilters = {}; // empty = All
  List<CalendarEventModel> _monthEvents = [];
  CalendarDaySummaryModel? _daySummary;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _api = widget.apiService ?? PiggyApiService();
    _loadMonthAndDay();
  }

  String _iso(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  Future<void> _loadMonthAndDay() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final start = DateTime(_focusedMonth.year, _focusedMonth.month, 1);
    final end = DateTime(_focusedMonth.year, _focusedMonth.month + 1, 0);
    try {
      final events = await (_local?.listCalendarEvents(
        startDate: _iso(start), endDate: _iso(end),
        eventTypes: _activeFilters.isEmpty ? null : _activeFilters.toList(),
      ) ?? _api.listCalendarEvents(
        startDate: _iso(start),
        endDate: _iso(end),
        eventTypes: _activeFilters.isEmpty ? null : _activeFilters.toList(),
      ));
      final day = await (_local?.getCalendarDaySummary(_iso(_selectedDate)) ?? _api.getCalendarDaySummary(_iso(_selectedDate)));
      if (mounted) {
        setState(() {
          _monthEvents = events;
          _daySummary = day;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _selectDate(DateTime d) async {
    setState(() => _selectedDate = d);
    try {
      final day = await (_local?.getCalendarDaySummary(_iso(d)) ?? _api.getCalendarDaySummary(_iso(d)));
      if (mounted) setState(() => _daySummary = day);
    } catch (_) {}
  }

  Future<void> _showCreateReminderDialog() async {
    final titleCtrl = TextEditingController();
    final descCtrl = TextEditingController();
    final formKey = GlobalKey<FormState>();

    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Add Reminder (${_iso(_selectedDate)})'),
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextFormField(
                controller: titleCtrl,
                decoration: const InputDecoration(labelText: 'Reminder Title'),
                validator: (v) => (v == null || v.trim().isEmpty) ? 'Enter a title' : null,
              ),
              const SizedBox(height: PiggySpacing.sm),
              TextFormField(
                controller: descCtrl,
                decoration: const InputDecoration(labelText: 'Notes (optional)'),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              await (_local?.createReminder(
                title: titleCtrl.text.trim(), description: descCtrl.text.trim(), reminderDate: _iso(_selectedDate),
              ) ?? _api.createReminder(
                title: titleCtrl.text.trim(),
                description: descCtrl.text.trim().isEmpty ? null : descCtrl.text.trim(),
                reminderDate: _iso(_selectedDate),
              ));
              if (ctx.mounted) Navigator.pop(ctx);
              await _loadMonthAndDay();
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
  }

  Color _colorForType(String type) {
    return switch (type) {
      'INCOME' => PiggyColors.income,
      'EXPENSE' => PiggyColors.expenses,
      'BILL' => PiggyColors.warning,
      'BUDGET' => PiggyColors.lavender,
      'SAVINGS_MILESTONE' => PiggyColors.blushPink,
      _ => PiggyColors.information,
    };
  }

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);
    const months = [
      'January', 'February', 'March', 'April', 'May', 'June',
      'July', 'August', 'September', 'October', 'November', 'December',
    ];

    final eventsByDay = <String, List<CalendarEventModel>>{};
    for (final e in _monthEvents) {
      eventsByDay.putIfAbsent(e.eventDate, () => []).add(e);
    }

    final filteredDayEvents = (_daySummary?.events ?? const <CalendarEventModel>[])
        .where((e) => _activeFilters.isEmpty || _activeFilters.contains(e.eventType))
        .toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Financial Calendar'),
        actions: [
          TextButton(
            onPressed: () {
              final now = DateTime.now();
              _focusedMonth = DateTime(now.year, now.month, 1);
              _selectedDate = DateTime(now.year, now.month, now.day);
              _loadMonthAndDay();
            },
            child: const Text('Today'),
          ),
          IconButton(
            tooltip: _agendaView ? 'Month View' : 'Agenda View',
            icon: Icon(_agendaView ? Icons.calendar_view_month_rounded : Icons.view_agenda_outlined),
            onPressed: () => setState(() => _agendaView = !_agendaView),
          ),
          IconButton(
            tooltip: 'Add Reminder',
            icon: const Icon(Icons.add_alert_outlined),
            onPressed: _showCreateReminderDialog,
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: PiggySpacing.lg),
            child: Row(
              children: [
                IconButton(
                  icon: const Icon(Icons.chevron_left_rounded),
                  onPressed: () {
                    _focusedMonth = DateTime(_focusedMonth.year, _focusedMonth.month - 1, 1);
                    _loadMonthAndDay();
                  },
                ),
                Expanded(
                  child: Text(
                    '${months[_focusedMonth.month - 1]} ${_focusedMonth.year}',
                    textAlign: TextAlign.center,
                    style: PiggyTypography.title(primary),
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.chevron_right_rounded),
                  onPressed: () {
                    _focusedMonth = DateTime(_focusedMonth.year, _focusedMonth.month + 1, 1);
                    _loadMonthAndDay();
                  },
                ),
              ],
            ),
          ),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: PiggySpacing.lg, vertical: PiggySpacing.xs),
            child: Row(
              children: [
                for (final entry in const [
                  ('INCOME', 'Income'),
                  ('EXPENSE', 'Expenses'),
                  ('BILL', 'Bills'),
                  ('BUDGET', 'Budgets'),
                  ('SAVINGS_MILESTONE', 'Savings'),
                  ('REMINDER', 'Reminders'),
                ])
                  Padding(
                    padding: const EdgeInsets.only(right: PiggySpacing.sm),
                    child: FilterChip(
                      label: Text(entry.$2),
                      selected: _activeFilters.contains(entry.$1),
                      onSelected: (sel) {
                        setState(() {
                          if (sel) {
                            _activeFilters.add(entry.$1);
                          } else {
                            _activeFilters.remove(entry.$1);
                          }
                        });
                        _loadMonthAndDay();
                      },
                      selectedColor: PiggyColors.blushPink.withValues(alpha: 0.45),
                    ),
                  ),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? PiggyErrorState(message: _error!, onRetry: _loadMonthAndDay)
                    : RefreshIndicator(
                        onRefresh: _loadMonthAndDay,
                        child: ListView(
                          padding: const EdgeInsets.all(PiggySpacing.lg),
                          children: [
                            if (!_agendaView) ...[
                              _buildMonthGrid(eventsByDay, primary, secondary),
                              const SizedBox(height: PiggySpacing.lg),
                            ],
                            if (_daySummary != null) ...[
                              PiggyCard(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      PiggyFormatter.formatIsoDate(_daySummary!.targetDate),
                                      style: PiggyTypography.title(primary),
                                    ),
                                    const SizedBox(height: PiggySpacing.sm),
                                    Row(
                                      children: [
                                        Expanded(
                                          child: Text(
                                            'In: ${PiggyFormatter.formatInr(_daySummary!.actualIncome, showDecimals: false)}',
                                            style: PiggyTypography.monoAmount(PiggyColors.income, fontSize: 12),
                                          ),
                                        ),
                                        Expanded(
                                          child: Text(
                                            'Out: ${PiggyFormatter.formatInr(_daySummary!.actualExpenses, showDecimals: false)}',
                                            style: PiggyTypography.monoAmount(PiggyColors.expenses, fontSize: 12),
                                          ),
                                        ),
                                        Expanded(
                                          child: Text(
                                            'Net: ${PiggyFormatter.formatInr(_daySummary!.netCashFlow, showDecimals: false)}',
                                            style: PiggyTypography.monoAmount(primary, fontSize: 12),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(height: PiggySpacing.md),
                            ],
                            if (_agendaView ? _monthEvents.isEmpty : filteredDayEvents.isEmpty)
                              const PiggyCard(
                                child: PiggyEmptyState(
                                  icon: Icons.event_available_outlined,
                                  title: 'No events',
                                  message: 'No financial events match this date and filter.',
                                ),
                              )
                            else
                              ...(_agendaView ? _monthEvents : filteredDayEvents).map((ev) {
                                final c = _colorForType(ev.eventType);
                                return Padding(
                                  padding: const EdgeInsets.only(bottom: PiggySpacing.sm),
                                  child: PiggyCard(
                                    padding: const EdgeInsets.all(PiggySpacing.md),
                                    child: Row(
                                      children: [
                                        Container(
                                          width: 10,
                                          height: 36,
                                          decoration: BoxDecoration(
                                            color: c,
                                            borderRadius: BorderRadius.circular(4),
                                          ),
                                        ),
                                        const SizedBox(width: PiggySpacing.md),
                                        Expanded(
                                          child: Column(
                                            crossAxisAlignment: CrossAxisAlignment.start,
                                            children: [
                                              Text(ev.title, style: PiggyTypography.body(primary, weight: FontWeight.w600)),
                                              Text(
                                                '${ev.eventType} · ${ev.status}${_agendaView ? ' · ${PiggyFormatter.formatIsoDate(ev.eventDate)}' : ''}',
                                                style: PiggyTypography.caption(secondary),
                                              ),
                                            ],
                                          ),
                                        ),
                                        if (ev.amount != null)
                                          Text(
                                            PiggyFormatter.formatInr(ev.amount!),
                                            style: PiggyTypography.monoAmount(c, fontSize: 13),
                                          ),
                                        if (ev.eventType == 'REMINDER' && ev.status == 'PENDING')
                                          IconButton(
                                            tooltip: 'Complete Reminder',
                                            icon: const Icon(Icons.check_circle_outline_rounded, color: PiggyColors.income),
                                            onPressed: () async {
                                              await (_local?.completeReminder(ev.sourceEntityId) ?? _api.completeReminder(ev.sourceEntityId));
                                              await _loadMonthAndDay();
                                            },
                                          ),
                                      ],
                                    ),
                                  ),
                                );
                              }),
                          ],
                        ),
                      ),
          ),
        ],
      ),
    );
  }

  Widget _buildMonthGrid(
    Map<String, List<CalendarEventModel>> eventsByDay,
    Color primary,
    Color secondary,
  ) {
    final daysInMonth = DateTime(_focusedMonth.year, _focusedMonth.month + 1, 0).day;
    final firstWeekday = DateTime(_focusedMonth.year, _focusedMonth.month, 1).weekday; // 1=Mon
    final leadingEmpty = firstWeekday - 1;
    final totalCells = leadingEmpty + daysInMonth;

    return PiggyCard(
      padding: const EdgeInsets.all(PiggySpacing.md),
      child: Column(
        children: [
          Row(
            children: const ['M', 'T', 'W', 'T', 'F', 'S', 'S']
                .map((d) => Expanded(child: Center(child: Text(d))))
                .toList(),
          ),
          const SizedBox(height: PiggySpacing.sm),
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 7,
              childAspectRatio: 1.0,
            ),
            itemCount: totalCells,
            itemBuilder: (context, idx) {
              if (idx < leadingEmpty) return const SizedBox.shrink();
              final dayNum = idx - leadingEmpty + 1;
              final d = DateTime(_focusedMonth.year, _focusedMonth.month, dayNum);
              final iso = _iso(d);
              final isSelected = _iso(_selectedDate) == iso;
              final dayEvents = eventsByDay[iso] ?? const <CalendarEventModel>[];

              return InkWell(
                onTap: () => _selectDate(d),
                borderRadius: BorderRadius.circular(PiggyRadius.sm),
                child: Container(
                  margin: const EdgeInsets.all(2),
                  decoration: BoxDecoration(
                    color: isSelected ? PiggyColors.coralPink.withValues(alpha: 0.22) : null,
                    borderRadius: BorderRadius.circular(PiggyRadius.sm),
                    border: isSelected ? Border.all(color: PiggyColors.coralPink) : null,
                  ),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(
                        '$dayNum',
                        style: PiggyTypography.body(primary, fontSize: 12, weight: isSelected ? FontWeight.w700 : FontWeight.w500),
                      ),
                      if (dayEvents.isNotEmpty)
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: dayEvents.take(3).map((e) {
                            return Container(
                              width: 5,
                              height: 5,
                              margin: const EdgeInsets.symmetric(horizontal: 1),
                              decoration: BoxDecoration(
                                color: _colorForType(e.eventType),
                                shape: BoxShape.circle,
                              ),
                            );
                          }).toList(),
                        ),
                    ],
                  ),
                ),
              );
            },
          ),
        ],
      ),
    );
  }
}

