import 'package:decimal/decimal.dart';
import '../../features/dashboard/models/dashboard_models.dart';
import '../datasources/local_piggy_data_source.dart';
import 'piggy_local_ledger_repository.dart';

/// Analytics use only effective income and expense records, not planned,
/// simulated, reversed, deleted or internal-transfer records.
class PiggyLocalAnalyticsRepository {
  final LocalPiggyDataSource source;
  PiggyLocalAnalyticsRepository(this.source);
  String _iso(DateTime d)=>d.toIso8601String().split('T').first;
  String _fmt(Decimal d)=>d.toStringAsFixed(2);
  Decimal _div(Decimal a,Decimal b)=>b==Decimal.zero?Decimal.zero:(a/b).toDecimal(scaleOnInfinitePrecision:8);
  String? _change(Decimal a,Decimal b)=>b<=Decimal.zero?null:_fmt(_div(a-b,b)*Decimal.fromInt(100));

  (DateTime,DateTime) _range(String period,String? start,String? end,DateTime ref) {
    final y=ref.year,m=ref.month;
    if(period=='custom') {
      if(start==null||end==null) throw ArgumentError('Choose both dates');
      final s=DateTime.parse(start),e=DateTime.parse(end);
      if(e.isBefore(s)) throw ArgumentError('Invalid date range');
      return (DateTime.utc(s.year,s.month,s.day),DateTime.utc(e.year,e.month,e.day));
    }
    return switch(period) {
      'last_month'=>(DateTime.utc(y,m-1),DateTime.utc(y,m,0)),
      'last_3_months'=>(DateTime.utc(y,m-2),DateTime.utc(y,m+1,0)),
      'last_6_months'=>(DateTime.utc(y,m-5),DateTime.utc(y,m+1,0)),
      'this_year'=>(DateTime.utc(y),DateTime.utc(y,12,31)),
      'last_year'=>(DateTime.utc(y-1),DateTime.utc(y-1,12,31)),
      'all_time'=>(DateTime.utc(2020),DateTime.utc(y,m,ref.day)),
      _=>(DateTime.utc(y,m),DateTime.utc(y,m+1,0)),
    };
  }
  Future<List<Map<String,Object?>>> _rows(DateTime start,DateTime end)=>source.db.query('piggy_transactions',
    where:"user_id = ? AND transaction_date BETWEEN ? AND ? AND is_deleted = 0 AND is_reversed = 0 AND is_simulated = 0 AND transaction_type IN ('INCOME','EXPENSE')",
    whereArgs:[PiggyLocalLedgerRepository.defaultUserId,_iso(start),_iso(end)],orderBy:'transaction_date ASC');
  Decimal _amount(Map<String,Object?> r)=>Decimal.parse(r['amount'] as String);
  Decimal _sum(Iterable<Map<String,Object?>> rows)=>rows.fold(Decimal.zero,(s,r)=>s+_amount(r));
  Future<AnalyticsOverviewModel> getAnalyticsOverview({String period='this_month',String? startDate,String? endDate,DateTime? referenceDate}) async {
    final (s,e)=_range(period,startDate,endDate,referenceDate??DateTime.now());
    final days=e.difference(s).inDays+1;
    final current=await _rows(s,e);
    final previous=await _rows(s.subtract(Duration(days:days)),s.subtract(const Duration(days:1)));
    final incomes=current.where((r)=>r['transaction_type']=='INCOME');
    final expenses=current.where((r)=>r['transaction_type']=='EXPENSE');
    final inc=_sum(incomes),exp=_sum(expenses),net=inc-exp;
    final pi=_sum(previous.where((r)=>r['transaction_type']=='INCOME'));
    final pe=_sum(previous.where((r)=>r['transaction_type']=='EXPENSE'));
    final rate=inc>Decimal.zero?_div(net,inc)*Decimal.fromInt(100):null;
    final pr=pi>Decimal.zero?_div(pi-pe,pi)*Decimal.fromInt(100):null;
    final aggregate=days<=31?'daily':days<=120?'weekly':'monthly';
    final buckets=<String,List<Map<String,Object?>>>{};
    for(final r in current) {
      final d=DateTime.parse('${r['transaction_date']}T00:00:00Z');
      final key=aggregate=='daily'?_iso(d):aggregate=='weekly'?_iso(d.subtract(Duration(days:d.weekday-1))):_iso(d).substring(0,7);
      (buckets[key]??=[]).add(r);
    }
    final trends=buckets.entries.map((b){
      final i=_sum(b.value.where((r)=>r['transaction_type']=='INCOME')),x=_sum(b.value.where((r)=>r['transaction_type']=='EXPENSE'));
      return AnalyticsTrendPointModel(key:b.key,label:b.key,income:_fmt(i),expenses:_fmt(x),netCashFlow:_fmt(i-x));
    }).toList()..sort((a,b)=>a.key.compareTo(b.key));
    final grouped=<String,List<Map<String,Object?>>>{};
    for(final r in expenses) {(grouped[r['category'] as String? ?? 'Other']??=[]).add(r);}
    final cats=grouped.entries.map((c)=>AnalyticsCategoryItemModel(category:c.key,amount:_fmt(_sum(c.value)),
      sharePct:_fmt(_div(_sum(c.value),exp)*Decimal.fromInt(100)),transactionCount:c.value.length)).toList()
      ..sort((a,b)=>Decimal.parse(b.amount).compareTo(Decimal.parse(a.amount)));
    final ranked=expenses.toList()..sort((a,b)=>_amount(b).compareTo(_amount(a)));
    return AnalyticsOverviewModel(startDate:_iso(s),endDate:_iso(e),aggregation:aggregate,
      summary:AnalyticsSummaryModel(totalIncome:_fmt(inc),totalExpenses:_fmt(exp),netSavings:_fmt(net),
        savingsRate:rate==null?null:_fmt(rate),avgDailyExpenses:_fmt(_div(exp,Decimal.fromInt(days))),
        avgTransactionAmount:_fmt(_div(exp,Decimal.fromInt(expenses.length))),incomeCount:incomes.length,expenseCount:expenses.length,
        incomeChangePct:_change(inc,pi),expenseChangePct:_change(exp,pe),savingsRateDiffPp:rate==null||pr==null?null:_fmt(rate-pr)),
      trends:trends,categories:cats,topExpenses:ranked.take(5).map((r)=>TransactionModel(
        id:r['id'] as String,title:r['title'] as String,amount:r['amount'] as String,
        transactionType:'EXPENSE',category:r['category'] as String,transactionDate:r['transaction_date'] as String,
        notes:r['notes'] as String?)).toList());
  }
  Future<String> exportAnalyticsCsv({String period='this_month',String? startDate,String? endDate}) async {
    final report=await getAnalyticsOverview(period:period,startDate:startDate,endDate:endDate);
    String cell(String x)=>'"${x.replaceAll('"','""')}"';
    String safeCategory(String x)=>RegExp(r'^[=+@\-\t\r]').hasMatch(x)?"'$x":x;
    String line(List<String> x)=>x.map(cell).join(',');
    return [
      line(['Report','Piggy Financial Analytics','Period','${report.startDate} to ${report.endDate}']),
      line(['Total Income',report.summary.totalIncome,'Total Expenses',report.summary.totalExpenses]),
      line(['Net Savings',report.summary.netSavings,'Savings Rate (%)',report.summary.savingsRate??'N/A']),
      '',line(['Category','Amount (INR)','Share (%)','Transactions']),
      ...report.categories.map((c)=>line([safeCategory(c.category),c.amount,c.sharePct,'${c.transactionCount}'])),
    ].join('\r\n');
  }
}
