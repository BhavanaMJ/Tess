import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/piggy/data/datasources/local_piggy_data_source.dart';
import 'package:tess/piggy/data/local/piggy_local_recurring_repository.dart';
void main(){
  sqfliteFfiInit();
  test('recurring schedules persist, preserve month-end anchor and do not duplicate postings',() async{
    final dir=await Directory.systemTemp.createTemp('pig-recurring');
    final source=LocalPiggyDataSource(overridePath:p.join(dir.path,'test.db'),factory:databaseFactoryFfi);
    await source.initialize();
    try{
      final repo=PiggyLocalRecurringRepository(source);
      await repo.createRecurringSchedule(title:'Rent',transactionType:'EXPENSE',amount:'100',category:'Housing',frequency:'MONTHLY',startDate:'2026-01-31');
      await repo.processDueOccurrences(referenceDate:DateTime(2026,2,28));
      await repo.processDueOccurrences(referenceDate:DateTime(2026,2,28));
      final pending=await repo.listRecurringOccurrences(status:'PENDING_APPROVAL');
      expect(pending.map((o)=>o.occurrenceDate),['2026-01-31','2026-02-28']);
      expect((await repo.listRecurringSchedules()).single.nextOccurrenceDate,'2026-03-31');
      await repo.approveOccurrence(pending.first.id);
      await repo.approveOccurrence(pending.first.id);
      await repo.skipOccurrence(pending.last.id);
      expect(await source.db.query('piggy_transactions'),hasLength(1));
      await repo.createRecurringSchedule(title:'Pay',transactionType:'INCOME',amount:'200',category:'Salary',frequency:'MONTHLY',startDate:'2026-02-28',postingMode:'AUTOMATIC');
      await repo.processDueOccurrences(referenceDate:DateTime(2026,2,28));
      await source.close();await source.initialize();
      await repo.processDueOccurrences(referenceDate:DateTime(2026,2,28));
      expect(await source.db.query('piggy_transactions'),hasLength(2));
      expect(await repo.listRecurringOccurrences(status:'POSTED'),hasLength(2));
    }finally{await source.close();await dir.delete(recursive:true);}
  });
}
