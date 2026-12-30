import 'dart:math';
import 'package:decimal/decimal.dart';
import '../../features/dashboard/models/dashboard_models.dart';
import '../datasources/local_piggy_data_source.dart';
import 'piggy_local_ledger_repository.dart';

/// Reads the same local ledger used by the dashboard. Planned events never
/// contribute to actual income or expenses.
class PiggyLocalCalendarRepository {
  final LocalPiggyDataSource source;
  PiggyLocalCalendarRepository(this.source);
  static const _user = PiggyLocalLedgerRepository.defaultUserId;

  Future<List<CalendarEventModel>> listCalendarEvents({
    required String startDate, required String endDate,
    List<String>? eventTypes, DateTime? referenceDate,
  }) async {
    if (endDate.compareTo(startDate) < 0) throw ArgumentError('Invalid date range');
    final db = source.db;
    final today = referenceDate ?? DateTime.now();
    final ref = DateTime.utc(today.year, today.month, today.day);
    final events = <CalendarEventModel>[];
    bool allowed(String type) => eventTypes == null || eventTypes.isEmpty || eventTypes.contains(type);
    void add(Map<String, Object?> row, String type, String date, String title,
        String status, String entity, {String? amount, String? time,
        String? description, String? category, bool actual = false, int? days,
        String suffix = ''}) {
      if (!allowed(type) || date.compareTo(startDate) < 0 || date.compareTo(endDate) > 0) return;
      final id = row['id'] as String;
      events.add(CalendarEventModel(eventId: '$type-$id$suffix', eventType: type,
        title: title, description: description, eventDate: date, eventTime: time,
        amount: amount, status: status, sourceEntityType: entity,
        sourceEntityId: id, category: category, isActual: actual, daysUntil: days));
    }
    final txs = await db.query('piggy_transactions',
      where: "user_id = ? AND transaction_date BETWEEN ? AND ? AND is_simulated = 0 AND is_deleted = 0 AND is_reversed = 0 AND transaction_type IN ('INCOME','EXPENSE')",
      whereArgs: [_user,startDate,endDate]);
    for (final r in txs) {
      add(r,r['transaction_type'] as String,r['transaction_date'] as String,r['title'] as String,
        'POSTED','TRANSACTION',amount:r['amount'] as String,description:r['notes'] as String?,
        category:r['category'] as String?,actual:true);
    }
    final bills = await db.query('piggy_bills', where:"user_id = ? AND due_date BETWEEN ? AND ? AND status != 'CANCELLED'",whereArgs:[_user,startDate,endDate]);
    for (final r in bills) {
      final date = r['due_date'] as String;
      final days = DateTime.parse('${date}T00:00:00Z').difference(ref).inDays;
      final status = r['status'] == 'PAID' ? 'PAID' : days < 0 ? 'OVERDUE' : days == 0 ? 'DUE_TODAY' : 'UPCOMING';
      add(r,'BILL',date,r['name'] as String,status,'BILL',amount:r['amount'] as String,
        description:r['notes'] as String?,category:r['category'] as String?,days:days);
    }
    final plans = await db.query('piggy_budget_plans', where:"user_id = ? AND status != 'ARCHIVED' AND (start_date BETWEEN ? AND ? OR end_date BETWEEN ? AND ?)",whereArgs:[_user,startDate,endDate,startDate,endDate]);
    for (final r in plans) {
      for (final edge in ['start','end']) {
        add(r,'BUDGET',r['${edge}_date'] as String,'${r['name']} ${edge}s',r['status'] as String,'BUDGET',
          amount:r['overall_limit'] as String?,suffix:edge);
      }
    }
    final jars = await db.query('piggy_savings_jars',where:"user_id = ? AND target_date BETWEEN ? AND ? AND status NOT IN ('COMPLETED','ARCHIVED')",whereArgs:[_user,startDate,endDate]);
    for (final r in jars) {
      add(r,'SAVINGS_MILESTONE',r['target_date'] as String,'Goal: ${r['name']}',r['status'] as String,'JAR',amount:r['target_amount'] as String);
    }
    final reminders = await db.query('piggy_reminders',where:'user_id = ? AND reminder_date BETWEEN ? AND ?',whereArgs:[_user,startDate,endDate]);
    for (final r in reminders) {
      add(r,'REMINDER',r['reminder_date'] as String,r['title'] as String,r['status'] as String,'REMINDER',
        description:r['description'] as String?,time:r['reminder_time'] as String?);
    }
    events.sort((a,b) => '${a.eventDate} ${a.eventTime ?? ''} ${a.eventId}'.compareTo('${b.eventDate} ${b.eventTime ?? ''} ${b.eventId}'));
    return events;
  }

  Future<CalendarDaySummaryModel> getCalendarDaySummary(String targetDate) async {
    final events = await listCalendarEvents(startDate:targetDate,endDate:targetDate,referenceDate:DateTime.parse(targetDate));
    final income = events.where((e) => e.isActual && e.eventType == 'INCOME');
    final expenses = events.where((e) => e.isActual && e.eventType == 'EXPENSE');
    final bills = events.where((e) => e.eventType == 'BILL' && e.status != 'PAID');
    Decimal total(Iterable<CalendarEventModel> list) => list.fold(Decimal.zero,(sum,e) => sum + Decimal.parse(e.amount ?? '0'));
    return CalendarDaySummaryModel(targetDate:targetDate,actualIncome:total(income).toStringAsFixed(2),
      actualExpenses:total(expenses).toStringAsFixed(2), netCashFlow:(total(income)-total(expenses)).toStringAsFixed(2),
      incomeCount:income.length,expenseCount:expenses.length,billsDueCount:bills.length,
      outstandingBillAmount:total(bills).toStringAsFixed(2),events:events);
  }

  Future<void> createReminder({required String title,String? description,required String reminderDate,String? reminderTime}) async {
    if (title.trim().isEmpty) throw ArgumentError('Enter a reminder title');
    final parsed = DateTime.tryParse(reminderDate);
    if (parsed == null || parsed.toIso8601String().split('T').first != reminderDate) throw ArgumentError('Invalid reminder date');
    final now = DateTime.now().toUtc();
    await source.db.insert('piggy_reminders',{
      'id':'rem-${now.microsecondsSinceEpoch}-${Random.secure().nextInt(1<<30)}',
      'user_id':_user,'title':title.trim(),'description':description,'reminder_date':reminderDate,
      'reminder_time':reminderTime,'status':'PENDING','notify_enabled':0,
      'created_at':now.toIso8601String(),'updated_at':now.toIso8601String(),
    });
  }
  Future<void> completeReminder(String id) async {
    final now = DateTime.now().toUtc().toIso8601String();
    await source.db.update('piggy_reminders',{'status':'COMPLETED','completed_at':now,'updated_at':now},
      where:"user_id = ? AND id = ? AND status = 'PENDING'",whereArgs:[_user,id]);
  }
}
