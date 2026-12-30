import 'dart:convert';
import 'dart:math';
import 'package:decimal/decimal.dart';
import 'package:sqflite/sqflite.dart';
import '../../features/dashboard/models/dashboard_models.dart';
import '../../features/dashboard/services/piggy_api_service.dart';
import 'piggy_local_analytics_repository.dart';
import 'piggy_local_ledger_repository.dart';

/// Local implementations of the existing UI's tool API contracts.
/// Instantiated only by the offline versions of the supported screens.
class PiggyLocalToolsService extends PiggyApiService {
  final PiggyLocalLedgerRepository ledger;
  PiggyLocalToolsService(this.ledger);
  Database get _db => ledger.dataSource.db;
  static const _user=PiggyLocalLedgerRepository.defaultUserId;
  String _id()=>'${DateTime.now().microsecondsSinceEpoch}-${Random.secure().nextInt(1<<30)}';
  String _now()=>DateTime.now().toUtc().toIso8601String();
  String _date()=>DateTime.now().toIso8601String().split('T').first;
  String _fmt(Decimal d)=>d.toStringAsFixed(2);
  Decimal _d(Object? o)=>Decimal.parse(o?.toString()??'0');
  Decimal _money(String value,{bool zero=false}) {
    final d=Decimal.tryParse(value);
    if(d==null||d<Decimal.zero||(!zero&&d==Decimal.zero)||d!=d.round(scale:2)) {
      throw ArgumentError('Enter a valid amount with at most two decimal places');
    }
    return d;
  }
  Decimal _max(Decimal a,Decimal b)=>a>b?a:b;
  Decimal _min(Decimal a,Decimal b)=>a<b?a:b;
  Decimal _div(Decimal a,Decimal b)=>(a/b).toDecimal(scaleOnInfinitePrecision:8);
  Future<Map<String,dynamic>> _row(DatabaseExecutor db,String table,String id) async {
    final rows=await db.query(table,where:'user_id = ? AND id = ?',whereArgs:[_user,id],limit:1);
    if(rows.isEmpty) throw StateError('Record not found');
    return Map<String,dynamic>.from(rows.single);
  }
  Future<void> _delete(String table,String id) async {
    await _db.delete(table,where:'user_id = ? AND id = ?',whereArgs:[_user,id]);
  }
  JournalEntryModel _journal(Map<String,dynamic> row)=>JournalEntryModel.fromJson({...row,
    'tags':jsonDecode(row['tags_json'] as String),'is_archived':row['is_archived']==1});
  static const _journalTypes=['DAILY_REFLECTION','PURCHASE_REFLECTION','SAVINGS_REFLECTION','MONTHLY_REVIEW','GOAL_REFLECTION','FINANCIAL_DECISION','FREE_FORM'];
  @override
  Future<List<JournalEntryModel>> listJournalEntries({String? search,String? entryType}) async {
    final rows=await _db.query('piggy_journal_entries',where:'user_id = ? AND is_archived = 0',whereArgs:[_user],orderBy:'entry_date DESC, created_at DESC');
    final q=(search??'').trim().toLowerCase();
    return rows.map((r)=>_journal(Map<String,dynamic>.from(r))).where((e)=>
      (entryType==null||entryType.isEmpty||entryType==e.entryType)&&
      ('${e.title} ${e.body} ${e.tags.join(' ')}').toLowerCase().contains(q)).toList();
  }
  @override
  Future<JournalEntryModel> createJournalEntry({required String title,required String body,String entryType='FREE_FORM',String? mood,List<String> tags=const []}) async {
    if(title.trim().isEmpty||body.trim().isEmpty||!_journalTypes.contains(entryType)) throw ArgumentError('Enter title, body and valid type');
    final row=<String,dynamic>{'id':_id(),'user_id':_user,'title':title.trim(),'body':body.trim(),
      'entry_type':entryType,'mood':mood,'entry_date':_date(),'tags_json':jsonEncode(tags.map((t)=>t.trim()).where((t)=>t.isNotEmpty).toSet().toList()),
      'is_archived':0,'created_at':_now(),'updated_at':_now()};
    await _db.insert('piggy_journal_entries',row);return _journal(row);
  }
  @override
  Future<JournalEntryModel> updateJournalEntry(String id,{String? title,String? body,String? entryType,String? mood}) async {
    if(title!=null&&title.trim().isEmpty||body!=null&&body.trim().isEmpty||entryType!=null&&!_journalTypes.contains(entryType)) throw ArgumentError('Invalid entry');
    final row=await _row(_db,'piggy_journal_entries',id);
    final fields=<String,Object?>{if(title!=null)'title':title.trim(),if(body!=null)'body':body.trim(),
      if(entryType!=null)'entry_type':entryType,if(mood!=null)'mood':mood.trim().isEmpty?null:mood.trim(),'updated_at':_now()};
    await _db.update('piggy_journal_entries',fields,where:'user_id = ? AND id = ?',whereArgs:[_user,id]);
    return _journal({...row,...fields});
  }
  @override
  Future<void> archiveJournalEntry(String id) async {
    await _db.update('piggy_journal_entries',{'is_archived':1,'updated_at':_now()},where:'user_id = ? AND id = ?',whereArgs:[_user,id]);
  }
  @override
  Future<void> deleteJournalEntry(String id)=>_delete('piggy_journal_entries',id);

  Future<EmergencyFundModel> _fund(DatabaseExecutor db) async {
    final rows=await db.query('piggy_emergency_funds',where:'user_id = ?',whereArgs:[_user]);
    if(rows.isEmpty) return EmergencyFundModel.fromJson({'recommendation':'Set up your emergency fund target.'});
    final row=rows.single;
    final target=_d(row['target_amount']),balance=_d(row['protected_balance']),ess=_d(row['monthly_essential_expenses']);
    final remains=_max(Decimal.zero,target-balance);
    final activities=await db.query('piggy_emergency_fund_activities',where:'user_id = ? AND fund_id = ?',whereArgs:[_user,row['id']],orderBy:'created_at DESC',limit:20);
    return EmergencyFundModel.fromJson({...row,'is_configured':true,'current_balance':_fmt(balance),'remaining_amount':_fmt(remains),
      'progress_pct':target>Decimal.zero?_fmt(_min(Decimal.fromInt(100),_div(balance,target)*Decimal.fromInt(100))):'0.00',
      'coverage_months':ess>Decimal.zero?_fmt(_div(balance,ess)):null,
      'recommendation':remains==Decimal.zero?'Recorded target reached.':'Recorded remaining target: ₹${_fmt(remains)}.',
      'recent_activities':activities.map((r)=>{...r,'is_reversed':r['is_reversed']==1}).toList()});
  }
  @override
  Future<EmergencyFundModel> getEmergencyFund()=>_fund(_db);
  @override
  Future<EmergencyFundModel> setupEmergencyFund({required String name,required int targetCoverageMonths,required String monthlyEssentialExpenses}) async {
    final ess=_money(monthlyEssentialExpenses,zero:true);
    if(name.trim().isEmpty||targetCoverageMonths<1||targetCoverageMonths>60) throw ArgumentError('Invalid fund target');
    return _db.transaction((txn) async {
      final old=await txn.query('piggy_emergency_funds',where:'user_id = ?',whereArgs:[_user]);
      final fields={'name':name.trim(),'target_coverage_months':targetCoverageMonths,'monthly_essential_expenses':_fmt(ess),
        'target_amount':_fmt(ess*Decimal.fromInt(targetCoverageMonths)),'updated_at':_now()};
      if(old.isEmpty) {
        await txn.insert('piggy_emergency_funds',{'id':_id(),'user_id':_user,'created_at':_now(),...fields});
      } else {
        if(old.single['linked_jar_id']!=null) throw StateError('Linked emergency funds must be managed through the linked jar');
        await txn.update('piggy_emergency_funds',fields,where:'user_id = ?',whereArgs:[_user]);
      }
      return _fund(txn);
    });
  }
  Future<EmergencyFundModel> _activity(String amount,{required bool withdraw,String? reason,String? notes}) async {
    final value=_money(amount);
    if(withdraw&&(reason??'').trim().isEmpty) throw ArgumentError('Withdrawal reason required');
    return _db.transaction((txn) async {
      final rows=await txn.query('piggy_emergency_funds',where:'user_id = ?',whereArgs:[_user]);
      if(rows.isEmpty) throw StateError('Configure emergency fund first');
      final row=rows.single;
      if(row['linked_jar_id']!=null) throw StateError('Manage linked funds through the linked jar');
      final next=_d(row['protected_balance'])+(withdraw?-value:value);
      if(next<Decimal.zero) throw StateError('Insufficient recorded emergency fund balance');
      await txn.insert('piggy_emergency_fund_activities',{'id':_id(),'user_id':_user,'fund_id':row['id'],
        'activity_type':withdraw?'WITHDRAWAL':'CONTRIBUTION','amount':_fmt(value),'reason':reason,'notes':notes,
        'activity_date':_date(),'created_at':_now()});
      await txn.update('piggy_emergency_funds',{'protected_balance':_fmt(next),'updated_at':_now()},where:'user_id = ?',whereArgs:[_user]);
      return _fund(txn);
    });
  }
  @override
  Future<EmergencyFundModel> contributeEmergencyFund({required String amount,String? notes})=>_activity(amount,withdraw:false,notes:notes);
  @override
  Future<EmergencyFundModel> withdrawEmergencyFund({required String amount,required String reason,String? notes})=>_activity(amount,withdraw:true,reason:reason,notes:notes);

  @override
  Future<List<SimulationModel>> listSimulations() async {
    final rows=await _db.query('piggy_simulations',where:'user_id = ? AND is_archived = 0',whereArgs:[_user],orderBy:'created_at DESC');
    return rows.map((r)=>SimulationModel.fromJson({...r,...Map<String,dynamic>.from(jsonDecode(r['results_json'] as String) as Map)})).toList();
  }
  @override
  Future<SimulationModel> createSimulation({required String name,required String scenarioType,required int durationMonths,required Map<String,dynamic> assumptions}) async {
    if(name.trim().isEmpty||durationMonths<1||durationMonths>120) throw ArgumentError('Invalid scenario');
    final dash=await ledger.fetchDashboardData();
    final analytics=await PiggyLocalAnalyticsRepository(ledger.dataSource).getAnalyticsOverview();
    final base=_d(dash.balance.availableBalance);
    final inc=_max(Decimal.zero,_d(analytics.summary.totalIncome)+_d(assumptions['monthly_income_delta']));
    final exp=_max(Decimal.zero,_d(analytics.summary.totalExpenses)+_d(assumptions['monthly_expense_delta']));
    final sav=_max(Decimal.zero,_d(assumptions['monthly_savings_contribution']));
    final purchase=_max(Decimal.zero,_d(assumptions['one_time_purchase_amount']));
    final purchaseMonth=assumptions['purchase_month'] as int? ?? 1;
    final target=assumptions['target_amount']==null?null:_d(assumptions['target_amount']);
    var balance=base,total=_max(Decimal.zero,_d(assumptions['starting_savings']));
    int? months=target!=null&&total>=target?0:null;
    final series=<Map<String,dynamic>>[];
    for(var m=1;m<=durationMonths;m++){
      final opening=balance,spent=m==purchaseMonth?purchase:Decimal.zero;
      balance=balance+inc-exp-spent-sav;total+=sav;
      if(target!=null&&months==null&&total>=target) months=m;
      series.add({'month_index':m,'opening_balance':_fmt(opening),'income':_fmt(inc),'expenses':_fmt(exp),
        'purchase_impact':_fmt(spent),'savings_contribution':_fmt(sav),'closing_balance':_fmt(balance),'cumulative_savings':_fmt(total)});
    }
    final result={'baseline_available_balance':_fmt(base),'projected_final_balance':_fmt(balance),
      'projected_total_savings':_fmt(total),'months_to_target':months,'monthly_series':series};
    final row={'id':_id(),'user_id':_user,'name':name.trim(),'scenario_type':scenarioType,
      'duration_months':durationMonths,'assumptions_json':jsonEncode(assumptions),'results_json':jsonEncode(result),
      'baseline_date':_date(),'calculation_version':'sim-v1.0','created_at':_now(),'updated_at':_now()};
    await _db.insert('piggy_simulations',row);return SimulationModel.fromJson({...row,...result});
  }
  @override
  Future<void> deleteSimulation(String id)=>_delete('piggy_simulations',id);

  @override
  Future<AffordabilityAssessmentModel> assessPurchaseAffordability({required String purchaseName,required String purchasePrice,
    String recurringMonthlyCost='0.00',int installmentMonths=1}) async {
    final price=_money(purchasePrice),rec=_money(recurringMonthlyCost,zero:true);
    if(installmentMonths<1||installmentMonths>120) throw ArgumentError('Invalid installment duration');
    final dash=await ledger.fetchDashboardData();
    final available=_d(dash.balance.availableBalance);
    final bills=await _db.query('piggy_bills',where:"user_id = ? AND status IN ('SCHEDULED','OVERDUE','CONFIRMED')",whereArgs:[_user]);
    final occurrences=await _db.rawQuery("""SELECT o.amount FROM piggy_recurring_occurrences o JOIN piggy_recurring_schedules s
      ON o.schedule_id=s.id AND o.user_id=s.user_id WHERE o.user_id=? AND o.status='PENDING_APPROVAL' AND s.transaction_type='EXPENSE'""",[_user]);
    final billTotal=bills.fold(Decimal.zero,(s,r)=>s+_d(r['amount']));
    final pending=occurrences.fold(Decimal.zero,(s,r)=>s+_d(r['amount']));
    final immediate=_div(price,Decimal.fromInt(installmentMonths));
    final remain=available-billTotal-pending-rec-immediate;
    final accounts=await ledger.listAccounts();
    final noData=accounts.isEmpty&&available<=Decimal.zero;
    final outcome=noData?'INSUFFICIENT_DATA':remain>=immediate*Decimal.parse('0.20')?'COMFORTABLE':
      remain>=Decimal.zero?'AFFORDABLE_WITH_CAUTION':'NOT_RECOMMENDED';
    return AffordabilityAssessmentModel(wishlistItemId:'adhoc',estimatedPrice:_fmt(price),availableBalance:_fmt(available),
      linkedJarBalance:'0.00',upcomingBillsTotal:_fmt(billTotal),pendingRecurringTotal:_fmt(pending),remainingProjectedBalance:_fmt(remain),
      outcome:outcome,explanation:noData?'No recorded account balance.':'Recorded funds after outlay and commitments: ₹${_fmt(remain)}.',
      limitations:'Read-only estimate using recorded balances and commitments. Future cash flow is not guaranteed; installment interest and fees are not included.');
  }
}
