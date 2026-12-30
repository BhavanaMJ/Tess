import 'dart:math';
import 'package:decimal/decimal.dart';
import 'package:sqflite/sqflite.dart';
import '../../features/dashboard/models/dashboard_models.dart';
import '../datasources/local_piggy_data_source.dart';
import 'piggy_local_ledger_repository.dart';

/// Records scheduled transactions in the local ledger, never moves real money.
/// Each occurrence and its ledger entry commit in the same SQLite transaction.
class PiggyLocalRecurringRepository {
  final LocalPiggyDataSource source;
  PiggyLocalRecurringRepository(this.source);
  static const user = PiggyLocalLedgerRepository.defaultUserId;
  String _now()=>DateTime.now().toUtc().toIso8601String();
  String _id()=>'${DateTime.now().microsecondsSinceEpoch}-${Random.secure().nextInt(1<<30)}';
  String _iso(DateTime d)=>d.toIso8601String().split('T').first;
  DateTime _next(DateTime date,int anchor,String frequency) {
    final d=DateTime.utc(date.year,date.month,date.day);
    if(frequency=='DAILY') return d.add(const Duration(days:1));
    if(frequency=='WEEKLY') return d.add(const Duration(days:7));
    if(frequency=='BIWEEKLY') return d.add(const Duration(days:14));
    final shift=frequency=='MONTHLY'?1:frequency=='QUARTERLY'?3:12;
    final month=DateTime.utc(d.year,d.month+shift);
    return DateTime.utc(month.year,month.month,min(anchor,DateTime.utc(month.year,month.month+1,0).day));
  }
  Future<List<RecurringScheduleModel>> listRecurringSchedules() async {
    final rows=await source.db.query('piggy_recurring_schedules',where:'user_id = ?',whereArgs:[user],orderBy:'next_occurrence_date ASC');
    return rows.map((r)=>RecurringScheduleModel.fromJson(Map<String,dynamic>.from(r))).toList();
  }
  Future<RecurringScheduleModel> createRecurringSchedule({required String title,required String transactionType,
    required String amount,required String category,String? paymentMethod,required String frequency,required String startDate,
    String postingMode='REQUIRE_CONFIRMATION'}) async {
    final value=Decimal.tryParse(amount);
    final date=DateTime.tryParse(startDate);
    if(title.trim().isEmpty||value==null||value<=Decimal.zero||value!=value.round(scale:2)||category.trim().isEmpty||
      date==null||_iso(date)!=startDate||!['INCOME','EXPENSE'].contains(transactionType)||
      !['DAILY','WEEKLY','BIWEEKLY','MONTHLY','QUARTERLY','YEARLY'].contains(frequency)||
      !['REQUIRE_CONFIRMATION','AUTOMATIC'].contains(postingMode)) throw ArgumentError('Check recurring schedule fields');
    final now=_now();
    final row=<String,Object?>{'id':_id(),'user_id':user,'title':title.trim(),'transaction_type':transactionType,
      'amount':value.toStringAsFixed(2),'category':category,'frequency':frequency,'start_date':startDate,
      'anchor_day':date.day,'next_occurrence_date':startDate,'payment_method':paymentMethod,'posting_mode':postingMode,
      'status':'ACTIVE','created_at':now,'updated_at':now};
    await source.db.insert('piggy_recurring_schedules',row);
    return RecurringScheduleModel.fromJson(Map<String,dynamic>.from(row));
  }
  Future<void> _set(String id,String status,String? requiredStatus) async {
    final now=_now();
    final count=await source.db.update('piggy_recurring_schedules',{'status':status,'updated_at':now,
      if(status=='PAUSED')'paused_at':now,if(status=='CANCELLED')'cancelled_at':now},
      where:requiredStatus==null?'id = ? AND user_id = ?':'id = ? AND user_id = ? AND status = ?',
      whereArgs:[id,user,if(requiredStatus!=null)requiredStatus]);
    if(count==0) throw StateError('Schedule missing or no longer in the expected state');
  }
  Future<void> pauseRecurringSchedule(String id)=>_set(id,'PAUSED','ACTIVE');
  Future<void> resumeRecurringSchedule(String id)=>_set(id,'ACTIVE','PAUSED');
  Future<void> cancelRecurringSchedule(String id)=>_set(id,'CANCELLED',null);
  Future<List<RecurringOccurrenceModel>> listRecurringOccurrences({String? status}) async {
    final rows=await source.db.rawQuery('''SELECT o.*, s.title AS schedule_title,s.transaction_type,s.category
      FROM piggy_recurring_occurrences o JOIN piggy_recurring_schedules s ON s.id=o.schedule_id AND s.user_id=o.user_id
      WHERE o.user_id = ? ${status==null?'':'AND o.status = ?'} ORDER BY o.occurrence_date ASC''',[user,if(status!=null)status]);
    return rows.map((r)=>RecurringOccurrenceModel.fromJson(Map<String,dynamic>.from(r))).toList();
  }
  Future<void> _post(DatabaseExecutor db,Map<String,Object?> o,Map<String,Object?> s) async {
    if(o['status']=='POSTED')return;
    if(o['status']!='PENDING_APPROVAL') throw StateError('Occurrence is not pending');
    final oid=o['id'] as String,tid='rec-$oid',now=_now();
    await db.insert('piggy_transactions',{'id':tid,'user_id':user,'title':s['title'],'transaction_type':s['transaction_type'],
      'amount':o['amount'],'category':s['category'],'category_id':s['category_id'],'account_id':s['account_id'],
      'payment_method':s['payment_method'],'notes':s['notes'],'transaction_date':o['occurrence_date'],
      'created_at':now,'updated_at':now});
    await db.update('piggy_recurring_occurrences',{'status':'POSTED','linked_transaction_id':tid,'posted_at':now,'updated_at':now},
      where:"id = ? AND user_id = ? AND status = 'PENDING_APPROVAL'",whereArgs:[oid,user]);
  }
  Future<void> processDueOccurrences({DateTime? referenceDate}) async {
    final date=_iso(referenceDate??DateTime.now());
    await source.runInTransaction((txn) async {
      final schedules=await txn.query('piggy_recurring_schedules',where:"user_id = ? AND status = 'ACTIVE' AND next_occurrence_date <= ?",whereArgs:[user,date]);
      for(final s in schedules) {
        var next=s['next_occurrence_date'] as String;
        var count=s['generated_count'] as int;
        for(var n=0;n<366&&next.compareTo(date)<=0;n++) {
          if(s['end_date']!=null&&next.compareTo(s['end_date'] as String)>0)break;
          if(s['max_occurrences']!=null&&count>=(s['max_occurrences'] as int))break;
          final now=_now();
          final row=<String,Object?>{'id':_id(),'schedule_id':s['id'],'user_id':user,'occurrence_date':next,
            'amount':s['amount'],'status':'PENDING_APPROVAL','created_at':now,'updated_at':now};
          await txn.insert('piggy_recurring_occurrences',row);
          if(s['posting_mode']=='AUTOMATIC')await _post(txn,row,s);
          next=_iso(_next(DateTime.parse(next),s['anchor_day'] as int,s['frequency'] as String));
          count++;
        }
        await txn.update('piggy_recurring_schedules',{'next_occurrence_date':next,'generated_count':count,'updated_at':_now()},
          where:'id = ? AND user_id = ?',whereArgs:[s['id'],user]);
      }
    });
  }
  Future<void> approveOccurrence(String occId) async {
    await source.runInTransaction((txn) async {
      final rows=await txn.query('piggy_recurring_occurrences',where:'id = ? AND user_id = ?',whereArgs:[occId,user]);
      if(rows.isEmpty)throw StateError('Occurrence not found');
      final o=rows.single;
      final schedules=await txn.query('piggy_recurring_schedules',where:'id = ? AND user_id = ?',whereArgs:[o['schedule_id'],user]);
      if(schedules.isEmpty)throw StateError('Schedule not found');
      await _post(txn,o,schedules.single);
    });
  }
  Future<void> skipOccurrence(String occId) async {
    await source.db.update('piggy_recurring_occurrences',{'status':'SKIPPED','updated_at':_now()},
      where:"id = ? AND user_id = ? AND status = 'PENDING_APPROVAL'",whereArgs:[occId,user]);
  }
}
