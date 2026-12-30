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
  String _day(DateTime d) => d.toIso8601String().split('T').first;
  DateTime _parseDay(String value) {
    final date = DateTime.tryParse(value);
    if (date == null || _day(date) != value) throw ArgumentError('Invalid date');
    return DateTime.utc(date.year, date.month, date.day);
  }

  @override
  Future<List<WishlistItemModel>> listWishlistItems({String? search,String? priority,String? status}) async {
    final rows = await _db.query('piggy_wishlist_items',where:'user_id = ?',whereArgs:[_user],orderBy:'created_at DESC');
    return rows.map(WishlistItemModel.fromJson).where((i) =>
      (priority == null || priority.isEmpty || i.priority == priority) &&
      (status == null || status.isEmpty || i.status == status) &&
      i.name.toLowerCase().contains((search ?? '').toLowerCase())).toList();
  }
  @override
  Future<WishlistItemModel> createWishlistItem({required String name,required String estimatedPrice,
    String category='Shopping',String priority='MEDIUM',String? desiredPurchaseDate,String? productUrl,String? notes}) async {
    if(name.trim().isEmpty || !['LOW','MEDIUM','HIGH','ESSENTIAL'].contains(priority)) throw ArgumentError('Invalid wishlist item');
    if(desiredPurchaseDate != null) _parseDay(desiredPurchaseDate);
    final row=<String,Object?>{'id':_id(),'user_id':_user,'name':name.trim(),'estimated_price':_fmt(_money(estimatedPrice)),
      'category':category,'priority':priority,'desired_purchase_date':desiredPurchaseDate,'product_url':productUrl,'notes':notes,
      'status':desiredPurchaseDate == null ? 'WISHLIST' : 'PLANNED','created_at':_now(),'updated_at':_now()};
    await _db.transaction((txn) async {
      await txn.insert('piggy_wishlist_items',row);
      if(desiredPurchaseDate != null) await txn.insert('piggy_purchase_plans',{
        'id':_id(),'user_id':_user,'wishlist_item_id':row['id'],'target_amount':row['estimated_price'],
        'planned_date':desiredPurchaseDate,'priority':priority,'notes':notes,'created_at':_now(),'updated_at':_now()});
    });
    return WishlistItemModel.fromJson(row);
  }
  @override
  Future<void> deleteWishlistItem(String itemId) async {
    await _db.transaction((txn) async {
      final row = await _row(txn,'piggy_wishlist_items',itemId);
      if(row['linked_transaction_id'] != null) throw StateError('Purchased items retain their expense record');
      await txn.delete('piggy_purchase_plans',where:'user_id = ? AND wishlist_item_id = ?',whereArgs:[_user,itemId]);
      await txn.delete('piggy_wishlist_items',where:'user_id = ? AND id = ?',whereArgs:[_user,itemId]);
    });
  }
  @override
  Future<AffordabilityAssessmentModel> assessWishlistAffordability(String itemId,{String? linkedJarId}) async {
    final item=await _row(_db,'piggy_wishlist_items',itemId);
    final base=await assessPurchaseAffordability(purchaseName:item['name'] as String,purchasePrice:item['estimated_price'] as String);
    final jar=linkedJarId == null ? null : await _row(_db,'piggy_savings_jars',linkedJarId);
    return AffordabilityAssessmentModel(wishlistItemId:itemId,estimatedPrice:base.estimatedPrice,
      availableBalance:base.availableBalance,linkedJarBalance:jar?['saved_amount'] as String? ?? '0.00',
      upcomingBillsTotal:base.upcomingBillsTotal,pendingRecurringTotal:base.pendingRecurringTotal,
      remainingProjectedBalance:base.remainingProjectedBalance,outcome:base.outcome,explanation:base.explanation,
      limitations:base.limitations+' Protected jar amounts are not added to available cash.');
  }
  @override
  Future<WishlistItemModel> completeWishlistPurchase(String itemId,{required String actualPrice,String category='Shopping',
    String? purchaseDate,String? notes}) async {
    final amount=_fmt(_money(actualPrice)), date=purchaseDate ?? _date();
    _parseDay(date);
    return _db.transaction((txn) async {
      final row=await _row(txn,'piggy_wishlist_items',itemId);
      if(row['status']=='PURCHASED' || row['linked_transaction_id'] != null) return WishlistItemModel.fromJson(row);
      if(row['status']=='CANCELLED') throw StateError('Item was cancelled');
      final txId=_id();
      // Same canonical ledger table as createTransaction, in the same transaction as the link.
      await txn.insert('piggy_transactions',{'id':txId,'user_id':_user,'title':row['name'],'amount':amount,
        'transaction_type':'EXPENSE','category':category,'transaction_date':date,'notes':notes ?? 'Purchased from wishlist',
        'created_at':_now(),'updated_at':_now()});
      final fields={'status':'PURCHASED','actual_price':amount,'linked_transaction_id':txId,'purchased_at':_now(),'updated_at':_now()};
      await txn.update('piggy_wishlist_items',fields,where:'user_id = ? AND id = ?',whereArgs:[_user,itemId]);
      await txn.update('piggy_purchase_plans',{'status':'COMPLETED','linked_transaction_id':txId,'completed_at':_now(),'updated_at':_now()},
        where:'user_id = ? AND wishlist_item_id = ?',whereArgs:[_user,itemId]);
      return WishlistItemModel.fromJson({...row,...fields});
    });
  }
  @override
  Future<List<PurchasePlanModel>> listPurchasePlans() async {
    final rows=await _db.rawQuery('SELECT p.*, w.name AS item_name FROM piggy_purchase_plans p JOIN piggy_wishlist_items w ON w.id=p.wishlist_item_id AND w.user_id=p.user_id WHERE p.user_id=?',[_user]);
    return rows.map((r)=>PurchasePlanModel.fromJson({...r,'remaining_amount':r['status']=='COMPLETED'?'0.00':r['target_amount'],
      'progress_pct':r['status']=='COMPLETED'?'100.00':'0.00'})).toList();
  }

  @override
  Future<List<ChallengeCatalogItemModel>> getChallengesCatalog() async => const [
    ChallengeCatalogItemModel(templateKey:'save_5k_30d',title:'₹5,000 in 30 Days',description:'Track recorded savings allocations.',challengeType:'SAVINGS_TARGET',suggestedTargetAmount:'5000.00',suggestedDays:30),
    ChallengeCatalogItemModel(templateKey:'no_spend_weekend',title:'No-Spend Weekend',description:'Track all recorded expenses over three days; essentials always come first.',challengeType:'NO_SPEND',suggestedTargetAmount:'0.00',suggestedDays:3),
    ChallengeCatalogItemModel(templateKey:'food_cap_14d',title:'Dining Cap (14 Days)',description:'Track Food & Dining expenses against a spending limit.',challengeType:'CATEGORY_SPENDING',suggestedTargetAmount:'2500.00',suggestedDays:14,category:'Food & Dining'),
  ];
  Future<ChallengeModel> _challenge(Map<String,Object?> row) async {
    final start=_parseDay(row['start_date'] as String),end=_parseDay(row['end_date'] as String);
    final today=_parseDay(_date());
    final upper=today.isBefore(end)?today:end;
    final type=row['challenge_type'];
    final savings=type=='SAVINGS_TARGET';
    final txs=await _db.query('piggy_transactions',where:'user_id = ? AND is_deleted=0 AND is_reversed=0 AND is_simulated=0 AND transaction_date BETWEEN ? AND ? AND transaction_type=?',
      whereArgs:[_user,_day(start),_day(upper),savings?'SAVINGS_ALLOCATION':'EXPENSE']);
    final current=txs.where((t)=>type!='CATEGORY_SPENDING'||t['category']==row['category']).fold(Decimal.zero,(s,t)=>s+_d(t['amount']));
    final target=_d(row['target_amount']);
    final elapsed=(today.difference(start).inDays+1).clamp(0,end.difference(start).inDays+1);
    final pct=type=='NO_SPEND' ? (current==Decimal.zero ? _div(Decimal.fromInt(elapsed.toInt()),Decimal.fromInt(end.difference(start).inDays+1))*Decimal.fromInt(100):Decimal.zero)
      : target==Decimal.zero ? Decimal.zero : _min(Decimal.fromInt(100),_div(current,target)*Decimal.fromInt(100));
    var status=row['status'] as String;
    if(status=='ACTIVE' && (savings && current>=target || today.isAfter(end))) {
      status=(savings ? current>=target : type=='NO_SPEND'?current==Decimal.zero:current<=target)?'COMPLETED':'EXPIRED';
      await _db.update('piggy_challenges',{'status':status,'updated_at':_now(),if(status=='COMPLETED')'completed_at':_now()},where:'user_id=? AND id=? AND status=?',whereArgs:[_user,row['id'],'ACTIVE']);
    }
    return ChallengeModel.fromJson({...row,'status':status,'current_value':_fmt(current),
      'remaining_value':_fmt(_max(Decimal.zero,target-current)),'progress_pct':_fmt(pct),
      'days_remaining':max(0,end.difference(today).inDays)});
  }
  @override
  Future<List<ChallengeModel>> listChallenges() async {
    final rows=await _db.query('piggy_challenges',where:'user_id=?',whereArgs:[_user],orderBy:'created_at DESC');
    return Future.wait(rows.map(_challenge));
  }
  @override
  Future<ChallengeModel> createChallenge({String? templateKey,required String title,String? description,required String challengeType,
    required String targetAmount,String? category,required String startDate,required String endDate}) async {
    if(title.trim().isEmpty || !['SAVINGS_TARGET','NO_SPEND','CATEGORY_SPENDING','BUDGET_ADHERENCE'].contains(challengeType) ||
      _parseDay(endDate).isBefore(_parseDay(startDate)) || challengeType=='CATEGORY_SPENDING'&&(category??'').trim().isEmpty) throw ArgumentError('Invalid challenge');
    final target=_money(targetAmount,zero:challengeType=='NO_SPEND');
    final row=<String,Object?>{'id':_id(),'user_id':_user,'title':title.trim(),'description':description,'template_key':templateKey,
      'challenge_type':challengeType,'target_amount':_fmt(target),'category':category,'start_date':startDate,'end_date':endDate,
      'status':'ACTIVE','created_at':_now(),'updated_at':_now()};
    await _db.insert('piggy_challenges',row);
    return _challenge(row);
  }
  Future<void> _transition(String table,String id,String next,List<String> allowed,String stamp) async {
    await _db.transaction((txn) async {
      final row=await _row(txn,table,id);
      if(!allowed.contains(row['status'])) throw StateError('Invalid status transition');
      await txn.update(table,{'status':next,'updated_at':_now(),stamp:next=='ACTIVE'?null:_now()},where:'user_id=? AND id=?',whereArgs:[_user,id]);
    });
  }
  @override
  Future<void> pauseChallenge(String id)=>_transition('piggy_challenges',id,'PAUSED',['ACTIVE'],'paused_at');
  @override
  Future<void> resumeChallenge(String id)=>_transition('piggy_challenges',id,'ACTIVE',['PAUSED'],'paused_at');
  @override
  Future<void> abandonChallenge(String id)=>_transition('piggy_challenges',id,'ABANDONED',['ACTIVE','PAUSED'],'abandoned_at');

  Future<StreakModel> _streak(Map<String,Object?> row) async {
    final start=_parseDay(row['start_date'] as String);
    final today=_parseDay(_date());
    final frozen=row['status']=='PAUSED'?row['paused_at']:row['status']=='ENDED'?row['ended_at']:null;
    final ref=frozen==null?today:_parseDay(_day(DateTime.parse(frozen as String).toLocal()));
    final jar=row['linked_jar_id'];
    final activities=await _db.query('piggy_jar_activities',where:"user_id=? AND activity_type='CONTRIBUTION' AND is_reversed=0"+(jar==null?'':' AND jar_id=?'),
      whereArgs:[_user,if(jar!=null)jar]);
    final byDate=<String,Decimal>{};
    for(final a in activities) {
      final date=_day(DateTime.parse(a['created_at'] as String).toLocal());
      byDate.update(date,(v)=>v+_d(a['amount']),ifAbsent:()=>_d(a['amount']));
    }
    final minimum=_d(row['min_amount']);
    var current=0,longest=0;
    var amount=Decimal.zero;
    var deadline=start;
    var cursor=start;
    while(!cursor.isAfter(ref)) {
      final next=row['cadence']=='MONTHLY'?DateTime.utc(cursor.year,cursor.month+1,1):
        cursor.add(Duration(days:row['cadence']=='WEEKLY'?7:1));
      final last=next.subtract(const Duration(days:1));
      final sum=byDate.entries.where((e)=>e.key.compareTo(_day(cursor))>=0 && e.key.compareTo(_day(last))<=0 && e.key.compareTo(_day(ref))<=0).fold(Decimal.zero,(s,e)=>s+e.value);
      final ongoing=!ref.isAfter(last);
      if(sum>=minimum) {current++;longest=max(longest,current);}
      else if(!ongoing) {current=0;}
      if(ongoing) {amount=sum;deadline=last;}
      cursor=next;
    }
    return StreakModel.fromJson({...row,'current_streak':current,'longest_streak':longest,'current_period_amount':_fmt(amount),
      'current_period_remaining':_fmt(_max(Decimal.zero,minimum-amount)),'next_deadline':_day(deadline)});
  }
  @override
  Future<List<StreakModel>> listStreaks() async => Future.wait((await _db.query('piggy_savings_streaks',where:'user_id=?',whereArgs:[_user])).map(_streak));
  @override
  Future<StreakModel> createStreak({required String name,required String cadence,required String minAmount,required String startDate,String? linkedJarId}) async {
    if(name.trim().isEmpty||!['DAILY','WEEKLY','MONTHLY'].contains(cadence)||_parseDay(startDate).year<1900) throw ArgumentError('Invalid streak');
    if(linkedJarId!=null) await _row(_db,'piggy_savings_jars',linkedJarId);
    final row=<String,Object?>{'id':_id(),'user_id':_user,'name':name.trim(),'cadence':cadence,'min_amount':_fmt(_money(minAmount)),
      'start_date':startDate,'linked_jar_id':linkedJarId,'status':'ACTIVE','created_at':_now(),'updated_at':_now()};
    await _db.insert('piggy_savings_streaks',row);return _streak(row);
  }
  @override
  Future<void> pauseStreak(String id)=>_transition('piggy_savings_streaks',id,'PAUSED',['ACTIVE'],'paused_at');
  @override
  Future<void> resumeStreak(String id)=>_transition('piggy_savings_streaks',id,'ACTIVE',['PAUSED'],'paused_at');
  @override
  Future<void> endStreak(String id)=>_transition('piggy_savings_streaks',id,'ENDED',['ACTIVE','PAUSED'],'ended_at');

  @override
  Future<HealthScoreModel> getHealthScore() async {
    final a=(await PiggyLocalAnalyticsRepository(ledger.dataSource).getAnalyticsOverview()).summary;
    final income=_d(a.totalIncome),expenses=_d(a.totalExpenses),rate=_d(a.savingsRate);
    final ratio=_div(_max(Decimal.zero,_min(Decimal.fromInt(30),rate)),Decimal.fromInt(30)).toDouble();
    final period=_date().substring(0,7);
    final rows=await _db.query('piggy_budget_plans',where:"user_id=? AND period_month=? AND status='ACTIVE'",whereArgs:[_user,period],orderBy:'created_at DESC');
    final limit=rows.isEmpty?Decimal.zero:_d(rows.first['overall_limit']);
    final util=limit>Decimal.zero?_div(expenses,limit).toDouble()*100:0.0;
    final jars=await _db.query('piggy_savings_jars',where:"user_id=? AND status IN ('ACTIVE','COMPLETED')",whereArgs:[_user]);
    final bills=await _db.query('piggy_bills',where:"user_id=? AND status IN ('SCHEDULED','OVERDUE')",whereArgs:[_user]);
    final pending=await _db.query('piggy_recurring_occurrences',where:"user_id=? AND status='PENDING_APPROVAL'",whereArgs:[_user]);
    final obligations=[...bills,...pending].fold(Decimal.zero,(s,r)=>s+_d(r['amount']));
    final balance=_d((await ledger.fetchDashboardData()).balance.availableBalance);
    final accounts=await ledger.listAccounts();
    final dims=<Map<String,dynamic>>[];
    void dim(String key,String name,int weight,int? score,String reason) {
      dims.add({'key':key,'name':name,'base_weight_pct':weight,'score':score,'available':score!=null,'reason':reason});
    }
    dim('cash_flow','Cash Flow Health',35,income==Decimal.zero&&expenses==Decimal.zero?null:income<=Decimal.zero?20:expenses>income?30:(60+ratio*40).round(),'Recorded monthly income ₹${_fmt(income)} and expenses ₹${_fmt(expenses)}.');
    dim('savings','Savings Health',25,income>Decimal.zero?(40+ratio*60).round():jars.isNotEmpty?50:null,'Recorded savings rate and active jars.');
    dim('budget','Budget Management',20,limit<=Decimal.zero?null:util<=80?95:util<=100?75:max(20,(60-min(50,util-100)).round()),limit<=Decimal.zero?'No active monthly budget.':'Recorded budget utilization ${util.toStringAsFixed(2)}%.');
    dim('commitments','Financial Commitments',20,accounts.isEmpty&&bills.isEmpty&&pending.isEmpty?null:obligations<=Decimal.zero?95:
      balance>=obligations*Decimal.parse('1.5')?85:balance>=obligations?65:30,'Recorded upcoming obligations ₹${_fmt(obligations)}.');
    final available=dims.where((d)=>d['available']==true);
    final coverage=available.fold<int>(0,(s,d)=>s+(d['base_weight_pct'] as int));
    final weighted=available.fold<int>(0,(s,d)=>s+(d['score'] as int)*(d['base_weight_pct'] as int));
    final score=coverage==0?0:(weighted/coverage).round();
    for(final d in dims) {d['effective_weight_pct']=d['available']==true?(100*(d['base_weight_pct'] as int)/coverage).round():0;}
    final band=coverage==0?'Insufficient Data':score>=90?'Excellent':score>=75?'Good':score>=60?'Fair':score>=40?'Developing':'Needs Attention';
    final recs=<String>[if(coverage<100)'Record missing inputs to improve coverage.',if(expenses>income)'Review the recorded cash-flow gap.'];
    return HealthScoreModel.fromJson({'period_label':period,'formula_version':'v1.0','overall_score':score,'band':band,
      'is_provisional':coverage<100,'confidence_level':coverage==0?'INSUFFICIENT':coverage==100?'HIGH':coverage>=50?'MEDIUM':'LOW',
      'data_coverage_pct':coverage,'dimensions':dims,'recommendations':recs,'disclaimer':'Personal tracking estimate using recorded data, not a credit score or financial advice.'});
  }
  @override
  Future<HealthScoreModel> refreshHealthScore()=>getHealthScore();

  @override
  Future<IntelligenceOverviewModel> getIntelligenceOverview() async {
    final a=(await PiggyLocalAnalyticsRepository(ledger.dataSource).getAnalyticsOverview()).summary;
    final income=_d(a.totalIncome),expenses=_d(a.totalExpenses);
    final period=_date().substring(0,7);
    final key='cash-flow-$period';
    final sufficient=income!=Decimal.zero||expenses!=Decimal.zero;
    if(sufficient) {
      final previous=await _db.query('piggy_intelligence_insights',where:'user_id=? AND dedup_key=?',whereArgs:[_user,key]);
      final deficit=expenses>income;
      final fields={'insight_type':'MONTHLY_CASH_FLOW','category':'CASH_FLOW','severity':deficit?'WARNING':'INFO','title':'Recorded monthly cash flow',
        'description':'Income ₹${_fmt(income)}; expenses ₹${_fmt(expenses)}.',
        'supporting_metrics_json':jsonEncode({'income':_fmt(income),'expenses':_fmt(expenses)}),
        'recommendation':deficit?'Review the recorded expenses and income.':'Review your recorded surplus and upcoming commitments.',
        'period_label':period,'updated_at':_now()};
      if(previous.isEmpty) {
        await _db.insert('piggy_intelligence_insights',{'id':_id(),'user_id':_user,'dedup_key':key,'created_at':_now(),...fields},conflictAlgorithm:ConflictAlgorithm.ignore);
      } else {
        await _db.update('piggy_intelligence_insights',fields,where:'user_id=? AND dedup_key=?',whereArgs:[_user,key]);
      }
    }
    final rows=sufficient?await _db.query('piggy_intelligence_insights',where:"user_id=? AND period_label=? AND status='ACTIVE'",whereArgs:[_user,period]):<Map<String,Object?>>[];
    final insights=rows.map((r)=>IntelligenceInsightModel.fromJson({...r,'supporting_metrics':jsonDecode(r['supporting_metrics_json'] as String),'is_read':r['is_read']==1})).toList();
    return IntelligenceOverviewModel(periodLabel:period,hasSufficientData:sufficient,insufficientDataMessage:sufficient?null:'Record income or expenses first.',
      totalActiveInsights:insights.length,criticalCount:insights.where((i)=>i.severity=='CRITICAL').length,warningCount:insights.where((i)=>i.severity=='WARNING').length,
      positiveCount:insights.where((i)=>i.severity=='POSITIVE').length,infoCount:insights.where((i)=>i.severity=='INFO').length,insights:insights,lastRefreshedAt:_now());
  }
  @override
  Future<IntelligenceOverviewModel> refreshIntelligenceInsights()=>getIntelligenceOverview();
  @override
  Future<void> dismissIntelligenceInsight(String insightId) async {
    await _db.update('piggy_intelligence_insights',{'status':'DISMISSED','dismissed_at':_now(),'updated_at':_now()},where:'user_id=? AND id=?',whereArgs:[_user,insightId]);
  }
  @override
  Future<void> markIntelligenceInsightRead(String insightId) async {
    await _db.update('piggy_intelligence_insights',{'is_read':1,'updated_at':_now()},where:'user_id=? AND id=?',whereArgs:[_user,insightId]);
  }
  @override
  Future<AIExplanationModel> explainIntelligenceInsight(String insightId) async {
    final row=await _row(_db,'piggy_intelligence_insights',insightId);
    return AIExplanationModel(insightId:insightId,aiAvailable:false,isAiGenerated:false,
      explanation:'${row['description']} ${row['recommendation']} Calculated locally from recorded transactions.');
  }
}
