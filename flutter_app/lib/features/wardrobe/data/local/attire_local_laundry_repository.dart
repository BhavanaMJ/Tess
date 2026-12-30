import 'dart:math';
import 'package:sqflite/sqflite.dart';
import '../../domain/entities/garment.dart';
import '../../domain/entities/laundry_batch.dart';
import '../../domain/entities/laundry_batch_item.dart';
import '../../domain/entities/laundry_history_entry.dart';
import '../../domain/entities/laundry_stats.dart';
import '../../domain/entities/laundry_status.dart';
import '../../domain/repositories/laundry_repository.dart';
import 'attire_local_data_source.dart';

/// Standalone Attire's laundry operations share the authoritative garment DB.
/// All batch and garment changes commit together; status alone is not a wear log.
class AttireLocalLaundryRepository implements LaundryRepository {
  final AttireLocalDataSource source;
  final String userId;
  AttireLocalLaundryRepository(this.source,this.userId);
  Future<Database> _db() async {
    if (!source.isInitialized) await source.initialize();
    return source.database.database;
  }
  String _now()=>DateTime.now().toUtc().toIso8601String();
  String _id()=>'${DateTime.now().microsecondsSinceEpoch}-${Random.secure().nextInt(1<<30)}';
  Future<Map<String,Object?>> _garment(DatabaseExecutor db,String id) async {
    final rows=await db.query('wardrobe_items',where:'id = ? AND user_id = ? AND is_deleted = 0',whereArgs:[id,userId]);
    if(rows.isEmpty) throw StateError('Garment not found');
    return rows.single;
  }
  Future<void> _status(DatabaseExecutor db,Map<String,Object?> g,String? status,
      {String? batch,String? notes,bool manual=false}) async {
    final id=g['id'] as String;
    final prev=g['laundry_status'] as String?;
    if(prev==status && g['active_batch_id']==batch) return;
    final now=_now();
    final washed=status=='CLEAN' && (prev=='WASHING'||prev=='DRYING');
    await db.update('wardrobe_items',{
      'laundry_status':status,'active_batch_id':batch,'updated_at':now,
      if(washed) 'wash_count':(g['wash_count'] as int)+1,
      if(washed) 'last_washed_date':now,
    },where:'id = ? AND user_id = ?',whereArgs:[id,userId]);
    await db.insert('attire_laundry_history',{
      'id':_id(),'user_id':userId,'garment_id':id,'batch_id':batch??g['active_batch_id'],
      'event_type':washed?'WASH_CYCLE_COMPLETED':'STATUS_CHANGE','previous_status':prev,
      'new_status':status,'source':manual?'MANUAL':'BATCH','notes':notes,'created_at':now,
    });
  }
  @override
  Future<List<Garment>> getLaundryItems({String? status,String? category,String? search,int page=1,int limit=50}) async {
    var garments=await source.getGarments(userId:userId,category:category,search:search);
    if(status!=null&&status.isNotEmpty) garments=garments.where((g)=>status=='UNASSIGNED'?g.laundryStatus==null:g.laundryStatus?.value==status.toUpperCase()).toList();
    return garments.skip((max(1,page)-1)*max(1,limit)).take(max(1,limit)).toList();
  }
  @override
  Future<LaundryStats> getLaundryStats() async {
    final g=await source.getGarments(userId:userId);
    int count(LaundryStatus? s)=>g.where((x)=>x.laundryStatus==s).length;
    final batches=await getBatches();
    return LaundryStats(totalGarments:g.length,cleanCount:count(LaundryStatus.clean),
      wornCount:count(LaundryStatus.worn),washingCount:count(LaundryStatus.washing),
      dryingCount:count(LaundryStatus.drying),storedCount:count(LaundryStatus.stored),
      unassignedCount:count(null),activeBatchesCount:batches.where((b)=>b.isActive).length);
  }
  @override
  Future<Garment> updateGarmentLaundryStatus(String garmentId,LaundryStatus? status,{String? notes,String? idempotencyKey}) async {
    final db=await _db();
    await db.transaction((txn) async {
      final g=await _garment(txn,garmentId);
      if(g['laundry_status']==status?.value) return;
      await _status(txn,g,status?.value,notes:notes,manual:true);
      if(g['active_batch_id']!=null) {
        await txn.update('attire_laundry_members',{'status':'REMOVED','current_status':status?.value},
          where:"user_id = ? AND batch_id = ? AND garment_id = ? AND status = 'ACTIVE'",
          whereArgs:[userId,g['active_batch_id'],garmentId]);
      }
    });
    return (await source.getGarmentById(garmentId,userId:userId))!;
  }
  @override
  Future<List<LaundryHistoryEntry>> getGarmentLaundryHistory(String garmentId) async {
    final db=await _db();
    final rows=await db.query('attire_laundry_history',where:'user_id = ? AND garment_id = ?',whereArgs:[userId,garmentId],orderBy:'created_at DESC');
    return rows.map((r)=>LaundryHistoryEntry(id:r['id'] as String,userId:userId,garmentId:garmentId,
      batchId:r['batch_id'] as String?,eventType:r['event_type'] as String,previousStatus:r['previous_status'] as String?,
      newStatus:r['new_status'] as String?,source:r['source'] as String,notes:r['notes'] as String?,
      createdAt:DateTime.parse(r['created_at'] as String))).toList();
  }
  Future<Map<String,Object?>> _batch(DatabaseExecutor db,String id) async {
    final r=await db.query('attire_laundry_batches',where:'user_id = ? AND id = ?',whereArgs:[userId,id]);
    if(r.isEmpty) throw StateError('Laundry batch not found');
    return r.single;
  }
  Future<LaundryBatch> _load(DatabaseExecutor db,Map<String,Object?> r) async {
    final id=r['id'] as String;
    final rows=await db.query('attire_laundry_members',where:'batch_id = ? AND user_id = ?',whereArgs:[id,userId],orderBy:'added_at');
    final items=rows.map((x)=>LaundryBatchItem(id:x['id'] as String,batchId:id,garmentId:x['garment_id'] as String,
      garmentName:x['garment_name'] as String,garmentCategory:x['garment_category'] as String?,
      thumbnailRef:x['thumbnail_ref'] as String?,currentLaundryStatus:x['current_status'] as String?,
      status:x['status'] as String,addedAt:DateTime.parse(x['added_at'] as String))).toList();
    return LaundryBatch(id:id,userId:userId,batchNumber:'BATCH-${id.split('-').first}',name:r['name'] as String,
      status:r['status'] as String,notes:r['notes'] as String?,items:items,itemsCount:items.where((i)=>i.status!='REMOVED').length,
      createdAt:DateTime.parse(r['created_at'] as String),updatedAt:DateTime.parse(r['updated_at'] as String),
      completedAt:r['completed_at']==null?null:DateTime.parse(r['completed_at'] as String));
  }
  Future<void> _add(DatabaseExecutor txn,String bid,List<String> ids,String status) async {
    for(final id in ids.toSet()) {
      final g=await _garment(txn,id);
      if(g['active_batch_id']==bid) continue;
      if(g['active_batch_id']!=null) throw StateError('Garment already belongs to another active batch');
      await txn.insert('attire_laundry_members',{'id':_id(),'user_id':userId,'batch_id':bid,'garment_id':id,
        'garment_name':g['name'],'garment_category':g['main_category'],'thumbnail_ref':g['thumbnail_ref'],
        'status':'ACTIVE','current_status':status,'added_at':_now()});
      await _status(txn,g,status,batch:bid);
    }
  }
  @override
  Future<LaundryBatch> createBatch(List<String> garmentIds,{String? name,String initialStatus='WASHING',String? notes,String? idempotencyKey}) async {
    if(garmentIds.isEmpty || !['WASHING','DRYING'].contains(initialStatus)) throw ArgumentError('Select garments and a valid laundry state');
    final db=await _db(); final id=_id(); final now=_now();
    return db.transaction((txn) async {
      await txn.insert('attire_laundry_batches',{'id':id,'user_id':userId,'name':name?.trim().isNotEmpty==true?name!.trim():'Laundry batch',
        'status':initialStatus,'notes':notes,'created_at':now,'updated_at':now});
      await _add(txn,id,garmentIds,initialStatus);
      return _load(txn,await _batch(txn,id));
    });
  }
  @override
  Future<List<LaundryBatch>> getBatches({String? status}) async {
    final db=await _db();
    final rows=await db.query('attire_laundry_batches',where:status==null?'user_id = ?':'user_id = ? AND status = ?',
        whereArgs:status==null?[userId]:[userId,status],orderBy:'created_at DESC');
    return Future.wait(rows.map((r)=>_load(db,r)));
  }
  @override
  Future<LaundryBatch?> getBatch(String batchId) async {
    final db=await _db();final r=await db.query('attire_laundry_batches',where:'id = ? AND user_id = ?',whereArgs:[batchId,userId]);
    return r.isEmpty?null:_load(db,r.single);
  }
  @override
  Future<Map<String,dynamic>> advanceBatchStatus(String batchId,String newStatus,{String? notes,String? idempotencyKey}) async {
    final db=await _db();
    return db.transaction((txn) async {
      final b=await _batch(txn,batchId);final old=b['status'];
      final updated=<String>[],skipped=<String>[];
      if(old!=newStatus) {
        if(!((old=='WASHING'&&['DRYING','COMPLETED','CANCELLED'].contains(newStatus))||
            (old=='DRYING'&&['COMPLETED','CANCELLED'].contains(newStatus)))) {
          throw StateError('Invalid batch transition');
        }
        final members=await txn.query('attire_laundry_members',where:"user_id = ? AND batch_id = ? AND status = 'ACTIVE'",whereArgs:[userId,batchId]);
        for(final m in members) {
          final id=m['garment_id'] as String;
          final rows=await txn.query('wardrobe_items',where:'id = ? AND user_id = ? AND is_deleted = 0',whereArgs:[id,userId]);
          if(rows.isEmpty||rows.single['active_batch_id']!=batchId) {skipped.add(id);continue;}
          final g=rows.single;
          final status=newStatus=='COMPLETED'?'CLEAN':newStatus=='CANCELLED'?g['laundry_status'] as String?:'DRYING';
          await _status(txn,g,status,batch:newStatus=='DRYING'?batchId:null,notes:notes);
          await txn.update('attire_laundry_members',{'current_status':status,'status':newStatus=='COMPLETED'?'COMPLETED':newStatus=='CANCELLED'?'REMOVED':'ACTIVE'},where:'id = ? AND user_id = ?',whereArgs:[m['id'],userId]);
          updated.add(id);
        }
        await txn.update('attire_laundry_batches',{'status':newStatus,'updated_at':_now(),if(newStatus=='COMPLETED')'completed_at':_now()},where:'id = ? AND user_id = ?',whereArgs:[batchId,userId]);
      }
      return {'batch_id':batchId,'new_batch_status':newStatus,'updated_garment_ids':updated,'skipped_garment_ids':skipped,'message':'Advanced to $newStatus'};
    });
  }
  @override
  Future<LaundryBatch> addItemsToBatch(String batchId,List<String> garmentIds) async {
    final db=await _db();
    return db.transaction((txn) async {
      final b=await _batch(txn,batchId);final status=b['status'] as String;
      if(!['WASHING','DRYING'].contains(status)) throw StateError('Batch is closed');
      await _add(txn,batchId,garmentIds,status);
      return _load(txn,b);
    });
  }
  @override
  Future<bool> removeItemFromBatch(String batchId,String garmentId) async {
    final db=await _db();
    return db.transaction((txn) async {
      await _batch(txn,batchId);
      final g=await _garment(txn,garmentId);
      final count=await txn.update('attire_laundry_members',{'status':'REMOVED'},where:"user_id = ? AND batch_id = ? AND garment_id = ? AND status = 'ACTIVE'",whereArgs:[userId,batchId,garmentId]);
      if(count>0 && g['active_batch_id']==batchId) await _status(txn,g,g['laundry_status'] as String?);
      return count>0;
    });
  }
}
