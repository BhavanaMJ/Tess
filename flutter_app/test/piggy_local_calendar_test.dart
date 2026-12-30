import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/piggy/data/datasources/local_piggy_data_source.dart';
import 'package:tess/piggy/data/local/piggy_local_calendar_repository.dart';
import 'package:tess/piggy/data/local/piggy_local_analytics_repository.dart';

void main() {
  sqfliteFfiInit();
  test('local calendar excludes reversed and simulated amounts and persists reminder completion', () async {
    final temp = await Directory.systemTemp.createTemp('pig-calendar-');
    final path = p.join(temp.path,'piggy.db');
    final source = LocalPiggyDataSource(overridePath:path,factory:databaseFactoryFfi);
    await source.initialize();
    try {
      const date = '2026-12-30';
      for (final row in [
        ['a','INCOME','1000.00',0,0],['b','EXPENSE','125.75',0,0],
        ['c','EXPENSE','500.00',1,0],['d','EXPENSE','800.00',0,1],
        ['e','SAVINGS_ALLOCATION','100.00',0,0],
      ]) {
        await source.db.insert('piggy_transactions',{
          'id':row[0],'user_id':'local-user','title':row[0],'transaction_type':row[1],
          'amount':row[2],'category':'Other','transaction_date':date,
          'is_simulated':row[3],'is_reversed':row[4],'created_at':date,'updated_at':date,
        });
      }
      final repo = PiggyLocalCalendarRepository(source);
      await repo.createReminder(title:'Rent',reminderDate:date);
      final summary = await repo.getCalendarDaySummary(date);
      expect(summary.actualIncome,'1000.00');
      expect(summary.actualExpenses,'125.75');
      expect(summary.netCashFlow,'874.25');
      final analytics=PiggyLocalAnalyticsRepository(source);
      final overview=await analytics.getAnalyticsOverview(period:'custom',startDate:date,endDate:date);
      expect(overview.summary.netSavings,'874.25');
      expect(overview.categories.single.amount,'125.75');
      expect(overview.topExpenses.single.id,'b');
      expect(await analytics.exportAnalyticsCsv(period:'custom',startDate:date,endDate:date),contains('125.75'));
      final reminders = await repo.listCalendarEvents(startDate:date,endDate:date,eventTypes:['REMINDER']);
      expect(reminders.single.title,'Rent');
      await repo.completeReminder(reminders.single.sourceEntityId);
      await source.close();
      await source.initialize();
      expect((await repo.listCalendarEvents(startDate:date,endDate:date,eventTypes:['REMINDER'])).single.status,'COMPLETED');
    } finally {
      await source.close();
      await temp.delete(recursive:true);
    }
  });
}
