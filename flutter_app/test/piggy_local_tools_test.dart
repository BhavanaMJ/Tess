import 'dart:io';
import 'package:decimal/decimal.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/piggy/data/datasources/local_piggy_data_source.dart';
import 'package:tess/piggy/data/local/piggy_local_ledger_repository.dart';
import 'package:tess/piggy/data/local/piggy_local_tools_service.dart';

void main(){
  sqfliteFfiInit();
  test('local journal, emergency fund, simulation and affordability persist without ledger mutations',() async {
    final dir=await Directory.systemTemp.createTemp('piggy-tools');
    final source=LocalPiggyDataSource(overridePath:p.join(dir.path,'test.db'),factory:databaseFactoryFfi);
    await source.initialize();
    try {
      final ledger=PiggyLocalLedgerRepository(source);
      final tools=PiggyLocalToolsService(ledger);
      await ledger.createAccount(name:'Cash',accountType:'CASH',openingBalance:Decimal.fromInt(1000));
      final journal=await tools.createJournalEntry(title:'Daily review',body:'Recorded expenses',tags:['home','home']);
      expect(journal.tags,['home']);
      await tools.updateJournalEntry(journal.id,title:'Updated review');
      expect((await tools.listJournalEntries(search:'updated')).single.id,journal.id);
      await tools.setupEmergencyFund(name:'Emergency',targetCoverageMonths:3,monthlyEssentialExpenses:'100');
      await tools.contributeEmergencyFund(amount:'100.10');
      await expectLater(tools.withdrawEmergencyFund(amount:'101',reason:'test'),throwsStateError);
      final fund=await tools.withdrawEmergencyFund(amount:'20.10',reason:'Medical');
      expect(fund.currentBalance,'80.00');expect(fund.targetAmount,'300.00');
      final sim=await tools.createSimulation(name:'Savings',scenarioType:'SAVINGS_PROJECTION',durationMonths:2,
        assumptions:{'monthly_savings_contribution':'100','one_time_purchase_amount':'50'});
      expect(sim.projectedFinalBalance,'750.00');
      expect(sim.projectedTotalSavings,'200.00');
      final assessment=await tools.assessPurchaseAffordability(purchaseName:'Test',purchasePrice:'200');
      expect(assessment.remainingProjectedBalance,'800.00');
      expect(await source.db.query('piggy_transactions'),isEmpty);
      await source.close();await source.initialize();
      expect((await tools.getEmergencyFund()).recentActivities,hasLength(2));
      expect((await tools.listSimulations()).single.id,sim.id);
      expect((await tools.listJournalEntries()).single.title,'Updated review');
      await tools.archiveJournalEntry(journal.id);
      expect(await tools.listJournalEntries(),isEmpty);
      await tools.deleteJournalEntry(journal.id);
      await tools.deleteSimulation(sim.id!);
      expect(await tools.listSimulations(),isEmpty);
    }finally{await source.close();await dir.delete(recursive:true);}
  });
}
