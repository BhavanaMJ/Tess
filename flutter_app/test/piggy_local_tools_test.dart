import 'dart:io';
import 'package:decimal/decimal.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:tess/piggy/data/datasources/local_piggy_data_source.dart';
import 'package:tess/piggy/data/local/piggy_local_ledger_repository.dart';
import 'package:tess/piggy/data/local/piggy_local_tools_service.dart';
import 'package:tess/piggy/data/local/piggy_local_jars_repository.dart';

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
  test('local wishlist purchase is atomic and idempotent; tools use recorded inputs', () async {
    final dir=await Directory.systemTemp.createTemp('piggy-more-tools');
    final source=LocalPiggyDataSource(overridePath:p.join(dir.path,'test.db'),factory:databaseFactoryFfi);
    await source.initialize();
    try {
      final tools=PiggyLocalToolsService(PiggyLocalLedgerRepository(source));
      final date=DateTime.now().toIso8601String().split('T').first;
      expect((await tools.getHealthScore()).band,'Insufficient Data');
      expect((await tools.getIntelligenceOverview()).hasSufficientData,isFalse);
      final user=PiggyLocalLedgerRepository.defaultUserId;
      await source.db.insert('piggy_reminders',{'id':'r','user_id':user,'title':'Pay rent','reminder_date':date,
        'created_at':DateTime.now().toIso8601String(),'updated_at':DateTime.now().toIso8601String()});
      final alertLedger=PiggyLocalLedgerRepository(source);
      expect((await alertLedger.listLocalNotifications()).single['title'],'Pay rent');
      expect((await alertLedger.fetchDashboardData()).notificationsUnreadCount,1);
      await source.db.update('piggy_reminders',{'status':'COMPLETED'},where:'id=?',whereArgs:['r']);
      expect(await alertLedger.listLocalNotifications(),isEmpty);
      final item=await tools.createWishlistItem(name:'Book',estimatedPrice:'250',desiredPurchaseDate:date);
      expect((await tools.listPurchasePlans()).single.wishlistItemId,item.id);
      final bought=await tools.completeWishlistPurchase(item.id,actualPrice:'240.25');
      expect((await tools.completeWishlistPurchase(item.id,actualPrice:'240.25')).linkedTransactionId,bought.linkedTransactionId);
      expect(await source.db.query('piggy_transactions'),hasLength(1));
      expect((await tools.listPurchasePlans()).single.status,'COMPLETED');
      await expectLater(tools.deleteWishlistItem(item.id),throwsStateError);
      final challenge=await tools.createChallenge(title:'Save',challengeType:'SAVINGS_TARGET',targetAmount:'100',startDate:date,endDate:date);
      final streak=await tools.createStreak(name:'Daily',cadence:'DAILY',minAmount:'100',startDate:date);
      final jars=PiggyLocalJarsRepository(source);
      final jar=await jars.createJar(name:'Goal',targetAmount:'1000');
      await jars.contributeToJar(jar.id,amount:'100');
      expect((await tools.listChallenges()).single.id,challenge.id);
      expect((await tools.listChallenges()).single.status,'COMPLETED');
      expect((await tools.listStreaks()).single.currentStreak,1);
      await tools.pauseStreak(streak.id);
      expect((await tools.listStreaks()).single.status,'PAUSED');
      await tools.resumeStreak(streak.id);
      final score=await tools.getHealthScore();
      expect(score.dataCoveragePct,greaterThan(0));
      final insights=await tools.getIntelligenceOverview();
      expect(insights.hasSufficientData,isTrue);
      final insight=insights.insights.single;
      expect((await tools.explainIntelligenceInsight(insight.id)).isAiGenerated,isFalse);
      await tools.markIntelligenceInsightRead(insight.id);
      expect((await tools.getIntelligenceOverview()).insights.single.isRead,isTrue);
      await tools.dismissIntelligenceInsight(insight.id);
      expect((await tools.refreshIntelligenceInsights()).insights,isEmpty);
      expect(await source.db.query('piggy_transactions'),hasLength(2));
      await source.close();await source.initialize();
      expect((await tools.listWishlistItems()).single.status,'PURCHASED');
      expect((await tools.listStreaks()).single.status,'ACTIVE');
    } finally {await source.close();await dir.delete(recursive:true);}
  });
}
