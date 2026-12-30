import 'dart:convert';
import 'dart:math';
import 'package:sqflite/sqflite.dart';
import '../../domain/entities/actual_wear_record.dart';
import '../../domain/entities/calendar_intelligence.dart';
import '../../domain/entities/garment.dart';
import '../../domain/entities/laundry_status.dart';
import '../../domain/entities/outfit.dart';
import '../../domain/entities/outfit_calendar_entry.dart';
import '../../domain/entities/outfit_item.dart';
import '../../domain/entities/outfit_plan.dart';
import '../../domain/entities/outfit_recommendation.dart';
import '../../domain/entities/weather_context.dart';
import '../../domain/repositories/calendar_repository.dart';
import '../../domain/repositories/outfit_repository.dart';
import '../models/outfit_model.dart';
import 'attire_local_data_source.dart';

/// Standalone local workflows; remote/TESS repositories are unchanged.
class AttireLocalOutfitRepository implements OutfitRepository, CalendarRepository {
  final AttireLocalDataSource source;
  final String userId;
  AttireLocalOutfitRepository(this.source, this.userId);

  Future<Database> _db() async {
    if (!source.isInitialized) await source.initialize();
    return source.database.database;
  }
  String _id() => '${DateTime.now().microsecondsSinceEpoch}-${Random.secure().nextInt(1 << 30)}';
  String _date(DateTime d) => '${d.year.toString().padLeft(4,'0')}-${d.month.toString().padLeft(2,'0')}-${d.day.toString().padLeft(2,'0')}';
  String _now() => DateTime.now().toUtc().toIso8601String();
  Future<List<Garment>> garments() async {
    await _db();
    return source.getGarments(userId:userId);
  }
  Map<String,dynamic> _decode(Map<String,Object?> row) =>
      Map<String,dynamic>.from(jsonDecode(row['payload'] as String) as Map);
  Future<List<Map<String,Object?>>> _rows(DatabaseExecutor db,String table) =>
      db.query(table,where:'user_id = ?',whereArgs:[userId]);
  Future<Map<String,Object?>> _row(DatabaseExecutor db,String table,String id) async {
    final rows=await db.query(table,where:'user_id = ? AND id = ?',whereArgs:[userId,id],limit:1);
    if(rows.isEmpty) throw StateError('Record not found');
    return rows.single;
  }
  Outfit _outfit(Map<String,dynamic> map) => OutfitModel.fromJson(map).toDomain();
  Map<String,dynamic> _item(Map<String,Object?> row) {
    final status=row['laundry_status'] as String?;
    final eligible=status=='CLEAN';
    return {
      'garment_id':row['id'], 'name':row['name'],'main_category':row['main_category'],
      'primary_color':row['primary_color'],'secondary_colors':jsonDecode(row['secondary_colors_json'] as String? ?? '[]'),
      'pattern':row['pattern'],'original_image_ref':row['original_image_ref'],
      'processed_image_ref':row['processed_image_ref'],'thumbnail_ref':row['thumbnail_ref'],
      'laundry_status':status,'is_eligible':eligible,
      'unavailability_reason':eligible?null:'Laundry status: ${status ?? "Unassigned"}',
    };
  }
  Future<List<Map<String,dynamic>>> _items(DatabaseExecutor db,List<String> ids,{bool strict=true}) async {
    final result=<Map<String,dynamic>>[];
    for(final id in ids.toSet()) {
      final rows=await db.query('wardrobe_items',where:'user_id = ? AND id = ? AND is_deleted = 0',whereArgs:[userId,id]);
      if(rows.isEmpty) {
        if(strict) throw StateError('Garment is missing or deleted');
        result.add({'garment_id':id,'name':'Removed garment','is_eligible':false,'unavailability_reason':'Removed garment'});
      } else {
        result.add(_item(rows.single));
      }
    }
    return result;
  }
  List<String> _ids(Map<String,dynamic> o) => List<String>.from(o['garment_ids'] as List? ?? []);
  Future<Map<String,dynamic>> _hydrate(DatabaseExecutor db,Map<String,dynamic> o) async {
    final items=await _items(db,_ids(o),strict:false);
    final reasons=items.where((i)=>i['is_eligible']!=true).map((i)=>'${i['name']}: ${i['unavailability_reason']}').toList();
    return {...o,'items':items,'is_available':reasons.isEmpty,'unavailable_reasons':reasons};
  }
  Future<Map<String,dynamic>> _saved(DatabaseExecutor db,String id,{bool allowDeleted=false}) async {
    final row=await _row(db,'attire_outfits',id);
    if(!allowDeleted && row['is_deleted']==1) throw StateError('Outfit deleted');
    return _hydrate(db,_decode(row));
  }
  Map<String,dynamic> _newOutfit(String id,String name,String occasion,List<String> ids,List<Map<String,dynamic>> items,
      {String? description,String? notes,bool favorite=false,OutfitSource creationSource=OutfitSource.manual,String? explanation}) =>
      {'id':id,'user_id':userId,'name':name,'description':description,'occasion':occasion,'notes':notes,
        'is_favourite':favorite,'creation_source':creationSource.value,'styling_explanation':explanation,
        'garment_ids':ids.toSet().toList(),'items':items,'wear_count':0,'created_at':_now(),'updated_at':_now()};
  @override
  Future<List<Outfit>> getOutfits({String? occasion,bool favouriteOnly=false,String? search}) async {
    final db=await _db(); final result=<Outfit>[];
    for(final row in await _rows(db,'attire_outfits')) {
      if(row['is_deleted']==1) continue;
      final o=_outfit(await _hydrate(db,_decode(row)));
      if(favouriteOnly&&!o.isFavourite) continue;
      if(occasion!=null&&occasion!='All'&&o.occasion.toLowerCase()!=occasion.toLowerCase()) continue;
      if(search!=null&&!('${o.name} ${o.description??""}').toLowerCase().contains(search.toLowerCase())) continue;
      result.add(o);
    }
    result.sort((a,b)=>b.updatedAt.compareTo(a.updatedAt));return result;
  }
  @override
  Future<Outfit> getOutfit(String id) async => _outfit(await _saved(await _db(),id));
  @override
  Future<Outfit> createOutfit({required String name,String? description,required String occasion,String? notes,
    bool isFavourite=false,OutfitSource creationSource=OutfitSource.manual,String? stylingExplanation,required List<String> garmentIds}) async {
    if(name.trim().isEmpty||garmentIds.isEmpty) throw ArgumentError('Outfit name and garments are required');
    final db=await _db();
    return db.transaction((txn) async {
      final o=_newOutfit(_id(),name.trim(),occasion,garmentIds,await _items(txn,garmentIds),
        description:description,notes:notes,favorite:isFavourite,creationSource:creationSource,explanation:stylingExplanation);
      await txn.insert('attire_outfits',{'id':o['id'],'user_id':userId,'payload':jsonEncode(o)});
      return _outfit(await _hydrate(txn,o));
    });
  }
  @override
  Future<Outfit> updateOutfit(String id,{String? name,String? description,String? occasion,String? notes,bool? isFavourite,String? stylingExplanation,List<String>? garmentIds}) async {
    if(name!=null&&name.trim().isEmpty||garmentIds!=null&&garmentIds.isEmpty) throw ArgumentError('Outfit name and garments are required');
    final db=await _db();
    return db.transaction((txn) async {
      final old=await _saved(txn,id);
      final o={...old,if(name!=null)'name':name.trim(),if(description!=null)'description':description,
        if(occasion!=null)'occasion':occasion,if(notes!=null)'notes':notes,if(isFavourite!=null)'is_favourite':isFavourite,
        if(stylingExplanation!=null)'styling_explanation':stylingExplanation,if(garmentIds!=null)'garment_ids':garmentIds.toSet().toList(),
        if(garmentIds!=null)'items':await _items(txn,garmentIds),'updated_at':_now()};
      await txn.update('attire_outfits',{'payload':jsonEncode(o)},where:'user_id = ? AND id = ?',whereArgs:[userId,id]);
      return _outfit(await _hydrate(txn,o));
    });
  }
  @override
  Future<void> deleteOutfit(String id) async {
    final db=await _db(); await db.update('attire_outfits',{'is_deleted':1},where:'user_id = ? AND id = ?',whereArgs:[userId,id]);
  }
  @override
  Future<Map<String,dynamic>> validateOutfit(List<String> garmentIds) async {
    final items=await _items(await _db(),garmentIds,strict:false);
    final conflicts=items.where((i)=>i['is_eligible']!=true).map((i)=>'${i['name']}: ${i['unavailability_reason']}').toList();
    return {'is_valid':items.isNotEmpty&&!items.any((i)=>i['name']=='Removed garment'),
      'is_wearable':items.isNotEmpty&&conflicts.isEmpty,'conflicts':conflicts};
  }
  OutfitItem _summary(Garment g) => OutfitItem(garmentId:g.id,name:g.name,mainCategory:g.mainCategory,
      primaryColor:g.primaryColor,secondaryColors:g.secondaryColors,pattern:g.pattern,originalImageRef:g.originalImageRef,
      processedImageRef:g.processedImageRef,thumbnailRef:g.thumbnailRef,laundryStatus:g.laundryStatus,
      isEligible:g.laundryStatus==LaundryStatus.clean);
  Future<List<OutfitRecommendation>> _recommend({String? seed,String? occasion,bool excludeWorn=true,bool favoritesOnly=false,int limit=5,String? colorPalette,String? comfortPreference}) async {
    if (limit <= 0) return [];
    final all = await garments();
    final requested = (occasion ?? 'Casual').trim();
    final pool = all.where((g) => g.laundryStatus == LaundryStatus.clean &&
        (!favoritesOnly || g.isFavorite)).toList()
      ..sort((a,b) => a.id.compareTo(b.id));
    String category(Garment g) => g.mainCategory.toLowerCase();
    String sub(Garment g) => (g.subcategory ?? '').toLowerCase();
    bool top(Garment g) => category(g).contains('top') ||
        (category(g).contains('ethnic') && sub(g) == 'kurtas');
    bool bottom(Garment g) => category(g).contains('bottom');
    bool single(Garment g) => category(g).contains('dress') ||
        (category(g).contains('ethnic') &&
            ['kurta sets','sarees','lehengas','anarkalis'].contains(sub(g)));
    const neutrals = {'black','white','grey','gray','beige','cream','navy','brown'};
    bool neutral(Garment g) => neutrals.contains(g.primaryColor.toLowerCase());
    final ranked = <({int score, OutfitRecommendation rec})>[];
    final seen = <String>{};
    void add(List<Garment> items) {
      if (seed != null && !items.any((g) => g.id == seed)) return;
      final palette = (colorPalette ?? '').trim().toLowerCase();
      if (palette.isNotEmpty && palette != 'any' &&
          !items.any((g) => g.primaryColor.toLowerCase().contains(palette) ||
              g.secondaryColors.any((c) => c.toLowerCase().contains(palette)))) return;
      if (requested.toLowerCase() != 'all' && items.any((g) =>
          g.occasions.isNotEmpty && !g.occasions.any((o) =>
              o.toLowerCase() == requested.toLowerCase()))) return;
      final ids = items.map((g) => g.id).toList();
      final key = (ids.toList()..sort()).join(':');
      if (!seen.add(key)) return;
      var score = 0;
      for (final g in items) {
        if (g.occasions.any((o) => o.toLowerCase() == requested.toLowerCase())) score += 4;
        if (g.isFavorite) score++;
        final comfort = (comfortPreference ?? '').trim().toLowerCase();
        if (comfort.isNotEmpty && comfort != 'any' &&
            (g.fit ?? '').toLowerCase().contains(comfort)) score += 2;
      }
      final balanced = items.length == 1 || items.any(neutral) ||
          items.map((g) => g.primaryColor.toLowerCase()).toSet().length == 1;
      if (balanced) score += 3;
      ranked.add((score:score,rec:OutfitRecommendation(id:key,
          name:items.map((g)=>g.name).join(' + '),occasion:requested,
          garments:items.map(_summary).toList(),garmentIds:ids,
          explanation: balanced
              ? 'Clean garments; neutral or matching colours. Occasion tags are respected where recorded.'
              : 'Clean garments with contrasting colours. Review the combination before wearing.',
          combinationFingerprint:key)));
    }
    for (final g in pool) {
      if (single(g)) add([g]);
      if (top(g)) {
        for (final b in pool.where(bottom)) {
          if (g.id != b.id) add([g,b]);
        }
      }
    }
    ranked.sort((a,b) {
      final byScore=b.score.compareTo(a.score);
      return byScore != 0 ? byScore : a.rec.id.compareTo(b.rec.id);
    });
    return ranked.take(limit).map((r)=>r.rec).toList();
  }

  @override
  Future<List<OutfitRecommendation>> generateRecommendations({String? occasion,bool excludeWorn=true,String? colorPalette,String? comfortPreference,bool favoritesOnly=false,int limit=5}) =>
      _recommend(occasion:occasion,excludeWorn:excludeWorn,colorPalette:colorPalette,comfortPreference:comfortPreference,favoritesOnly:favoritesOnly,limit:limit);
  @override
  Future<List<OutfitRecommendation>> generateGuidedStyling(String seedGarmentId,{String? occasion,bool excludeWorn=true,int limit=3}) =>
      _recommend(seed:seedGarmentId,occasion:occasion,excludeWorn:excludeWorn,limit:limit);

  OutfitPlan _plan(Map<String,dynamic> p) {
    final o=_outfit(Map<String,dynamic>.from(p['outfit'] as Map));
    return OutfitPlan(id:p['id'] as String,userId:userId,outfitId:o.id,outfitName:o.name,outfit:o,
      plannedDate:p['planned_date'] as String,occasion:p['occasion'] as String,notes:p['notes'] as String?,
      isWorn:p['is_worn']==true,isAvailable:o.isAvailable,createdAt:DateTime.parse(p['created_at'] as String),
      updatedAt:DateTime.parse(p['updated_at'] as String));
  }
  ActualWearRecord _wear(Map<String,dynamic> w) {
    final o=_outfit(Map<String,dynamic>.from(w['outfit'] as Map));
    return ActualWearRecord(id:w['id'] as String,userId:userId,outfitId:o.id,outfitName:o.name,outfit:o,
      actualWornDate:w['actual_date'] as String,wornAt:DateTime.parse(w['worn_at'] as String),
      garmentsUpdated:_ids(w),wearCount:w['wear_count'] as int? ?? 1,notes:w['notes'] as String?,planId:w['plan_id'] as String?,
      createdAt:DateTime.parse(w['created_at'] as String));
  }
  Future<Map<String,dynamic>> _planPayload(DatabaseExecutor db,Map<String,Object?> row) async {
    final p=_decode(row);
    p['outfit']=await _hydrate(db,Map<String,dynamic>.from(p['outfit'] as Map));
    p['is_worn']=(await db.query('attire_outfit_wears',where:'user_id = ? AND plan_id = ?',whereArgs:[userId,row['id']],limit:1)).isNotEmpty;
    return p;
  }
  @override
  Future<OutfitPlan> createPlan({required String outfitId,required DateTime plannedDate,required String occasion,String? notes,List<String>? itemIds}) async {
    final db=await _db();
    return db.transaction((txn) async {
      final o=outfitId=='custom_clothes'
          ? _newOutfit('custom_clothes','Selected clothes',occasion,itemIds??[],await _items(txn,itemIds??[]))
          : await _saved(txn,outfitId);
      if(_ids(o).isEmpty&&(notes??'').trim().isEmpty) throw ArgumentError('Choose clothes or add notes');
      final p={'id':_id(),'outfit':o,'planned_date':_date(plannedDate),'occasion':occasion,'notes':notes,'created_at':_now(),'updated_at':_now()};
      await txn.insert('attire_outfit_plans',{'id':p['id'],'user_id':userId,'planned_date':p['planned_date'],'payload':jsonEncode(p)});
      return _plan(p);
    });
  }
  @override
  Future<OutfitPlan> updatePlan({required String planId,DateTime? plannedDate,String? occasion,String? notes}) async {
    final db=await _db();
    return db.transaction((txn) async {
      final row=await _row(txn,'attire_outfit_plans',planId);
      final old=await _planPayload(txn,row);
      final p={...old,if(plannedDate!=null)'planned_date':_date(plannedDate),if(occasion!=null)'occasion':occasion,if(notes!=null)'notes':notes,'updated_at':_now()};
      await txn.update('attire_outfit_plans',{'planned_date':p['planned_date'],'payload':jsonEncode(p)},where:'user_id = ? AND id = ?',whereArgs:[userId,planId]);
      return _plan(p);
    });
  }
  @override
  Future<void> deletePlan(String planId) async {
    final db=await _db();await db.delete('attire_outfit_plans',where:'user_id = ? AND id = ?',whereArgs:[userId,planId]);
  }
  DateTime _wearTime(DateTime date) {
    final now=DateTime.now();
    if(_date(date).compareTo(_date(now))>0) throw ArgumentError('Cannot confirm a future wear');
    return (_date(date)==_date(now)?now:DateTime(date.year,date.month,date.day,12)).toUtc();
  }
  Future<void> _recountGarment(DatabaseExecutor db,String id,{int delta=0}) async {
    final rows=await db.query('wardrobe_items',where:'user_id = ? AND id = ?',whereArgs:[userId,id]);
    if(rows.isEmpty) return;
    final events=await db.query('attire_wear_events',columns:['worn_at'],where:'user_id = ? AND garment_id = ?',whereArgs:[userId,id],orderBy:'worn_at DESC',limit:1);
    final base=await db.query('attire_wear_baseline',where:'user_id = ? AND garment_id = ?',whereArgs:[userId,id]);
    final times=[if(events.isNotEmpty) events.first['worn_at'] as String,if(base.isNotEmpty&&base.first['last_worn_date']!=null)base.first['last_worn_date'] as String]..sort();
    await db.update('wardrobe_items',{'wear_count':max(0,(rows.first['wear_count'] as int)+delta),
      'last_worn_date':times.isEmpty?null:times.last,'updated_at':_now()},where:'user_id = ? AND id = ?',whereArgs:[userId,id]);
  }
  Future<void> _recountOutfit(DatabaseExecutor db,String? id) async {
    if(id==null||id=='custom_clothes') return;
    final rows=await db.query('attire_outfits',where:'user_id = ? AND id = ?',whereArgs:[userId,id]);
    if(rows.isEmpty) return;
    final o=_decode(rows.first);
    final wears=await db.query('attire_outfit_wears',where:'user_id = ? AND outfit_id = ?',whereArgs:[userId,id],orderBy:'actual_date DESC');
    o['wear_count']=wears.length;
    o['last_worn_date']=wears.isEmpty?null:_decode(wears.first)['worn_at'];o['updated_at']=_now();
    await db.update('attire_outfits',{'payload':jsonEncode(o)},where:'user_id = ? AND id = ?',whereArgs:[userId,id]);
  }
  @override
  Future<ActualWearRecord> recordActualWear({String? outfitId,List<String> garmentIds=const [],required DateTime actualWornDate,
    String? planId,String? notes,String? idempotencyKey}) async {
    final when=_wearTime(actualWornDate);final db=await _db();
    return db.transaction((txn) async {
      if(idempotencyKey!=null) {
        final prior=await txn.query('attire_outfit_wears',where:'user_id = ? AND idempotency_key = ?',whereArgs:[userId,idempotencyKey]);
        if(prior.isNotEmpty) return _wear(_decode(prior.first));
      }
      Map<String,dynamic> o;
      if(planId!=null) {
        final p=_decode(await _row(txn,'attire_outfit_plans',planId));
        final prior=await txn.query('attire_outfit_wears',where:'user_id = ? AND plan_id = ?',whereArgs:[userId,planId]);
        if(prior.isNotEmpty) throw StateError('This plan is already confirmed');
        o=Map<String,dynamic>.from(p['outfit'] as Map);
      } else if(outfitId!=null&&outfitId!='custom_clothes') {
        o=await _saved(txn,outfitId);
      } else {
        o=_newOutfit('custom_clothes','Selected clothes','Casual',garmentIds,await _items(txn,garmentIds));
      }
      final ids=garmentIds.isNotEmpty?garmentIds.toSet().toList():_ids(o);
      if(ids.isEmpty&&(notes??'').trim().isEmpty) throw ArgumentError('Choose clothes or enter notes');
      final items=await _items(txn,ids);
      o={...o,'garment_ids':ids,'items':items};
      final id=_id();
      final w={'id':id,'outfit':o,'actual_date':_date(actualWornDate),'worn_at':when.toIso8601String(),'created_at':_now(),
        'garment_ids':ids,'notes':notes,'plan_id':planId,'wear_count':1};
      await txn.insert('attire_outfit_wears',{'id':id,'user_id':userId,'actual_date':w['actual_date'],'plan_id':planId,
        'outfit_id':o['id'],'idempotency_key':idempotencyKey,'payload':jsonEncode(w)});
      for(final item in items) {
        final gid=item['garment_id'] as String;
        final g=(await txn.query('wardrobe_items',where:'user_id = ? AND id = ?',whereArgs:[userId,gid])).single;
        // Preserve pre-existing lifetime history while keeping grouped events reversible.
        await txn.insert('attire_wear_baseline',{'user_id':userId,'garment_id':gid,'last_worn_date':g['last_worn_date']},
          conflictAlgorithm:ConflictAlgorithm.ignore);
        await txn.insert('attire_wear_events',{'id':_id(),'user_id':userId,'garment_id':gid,'garment_name':item['name'],
          'worn_at':when.toIso8601String(),'created_at':_now(),'outfit_wear_id':id});
        await _recountGarment(txn,gid,delta:1);
      }
      await _recountOutfit(txn,o['id'] as String);
      return _wear(w);
    });
  }
  @override
  Future<ActualWearRecord> updateActualWear({required String wearId,DateTime? actualWornDate,String? notes}) async {
    final when=actualWornDate==null?null:_wearTime(actualWornDate);final db=await _db();
    return db.transaction((txn) async {
      final row=await _row(txn,'attire_outfit_wears',wearId);
      final w={..._decode(row),if(actualWornDate!=null)'actual_date':_date(actualWornDate),if(when!=null)'worn_at':when.toIso8601String(),if(notes!=null)'notes':notes};
      await txn.update('attire_outfit_wears',{'actual_date':w['actual_date'],'payload':jsonEncode(w)},where:'user_id = ? AND id = ?',whereArgs:[userId,wearId]);
      if(when!=null) {
        await txn.update('attire_wear_events',{'worn_at':when.toIso8601String()},where:'user_id = ? AND outfit_wear_id = ?',whereArgs:[userId,wearId]);
        for(final gid in _ids(w)) {await _recountGarment(txn,gid);}
        await _recountOutfit(txn,row['outfit_id'] as String?);
      }
      return _wear(w);
    });
  }
  @override
  Future<void> deleteActualWear(String wearId) async {
    final db=await _db();
    await db.transaction((txn) async {
      final row=await _row(txn,'attire_outfit_wears',wearId);
      final w=_decode(row);
      await txn.delete('attire_wear_events',where:'user_id = ? AND outfit_wear_id = ?',whereArgs:[userId,wearId]);
      await txn.delete('attire_outfit_wears',where:'user_id = ? AND id = ?',whereArgs:[userId,wearId]);
      for(final gid in _ids(w)) {await _recountGarment(txn,gid,delta:-1);}
      await _recountOutfit(txn,row['outfit_id'] as String?);
    });
  }
  @override
  Future<Map<String,dynamic>> wearOutfit(String id,{String? notes,String? idempotencyKey}) async {
    final w=await recordActualWear(outfitId:id,actualWornDate:DateTime.now(),notes:notes,idempotencyKey:idempotencyKey);
    return {'outfit_id':id,'worn_at':w.wornAt.toIso8601String(),'garments_updated':w.garmentsUpdated,'wear_count':(await getOutfit(id)).wearCount};
  }
  @override
  Future<List<ActualWearRecord>> getOutfitHistory({int limit=50}) async {
    final db=await _db();final rows=await db.query('attire_outfit_wears',where:'user_id = ?',whereArgs:[userId],orderBy:'actual_date DESC',limit:limit);
    return rows.map((r)=>_wear(_decode(r))).toList();
  }
  @override
  Future<List<OutfitPlan>> getUpcomingPlans({int limit=10}) async {
    final db=await _db();final rows=await db.query('attire_outfit_plans',where:'user_id = ? AND planned_date >= ?',whereArgs:[userId,_date(DateTime.now())],orderBy:'planned_date',limit:limit);
    return [for(final row in rows)_plan(await _planPayload(db,row))];
  }
  @override
  Future<CalendarDayDetail> getDayDetail(DateTime date) async {
    final db=await _db();final day=_date(date);
    final plans=await db.query('attire_outfit_plans',where:'user_id = ? AND planned_date = ?',whereArgs:[userId,day]);
    final wears=await db.query('attire_outfit_wears',where:'user_id = ? AND actual_date = ?',whereArgs:[userId,day]);
    return CalendarDayDetail(date:day,plans:[for(final row in plans)_plan(await _planPayload(db,row))],
      actualWears:wears.map((r)=>_wear(_decode(r))).toList(),hasPlan:plans.isNotEmpty,hasActualWear:wears.isNotEmpty,weather:await getWeather(date));
  }
  @override
  Future<List<CalendarDayDetail>> getWeekView(DateTime startDate) async =>
      [for(var i=0;i<7;i++)await getDayDetail(DateTime(startDate.year,startDate.month,startDate.day+i))];
  @override
  Future<List<CalendarDayDetail>> getMonthView(int year,int month) async =>
      [for(var i=1;i<=DateTime(year,month+1,0).day;i++)await getDayDetail(DateTime(year,month,i))];
  @override
  Future<RepetitionCheck> checkRepetition({required String outfitId,required DateTime date,int windowDays=14}) async {
    final db=await _db();final day=_date(date);final first=_date(date.subtract(Duration(days:windowDays)));
    final rows=await db.query('attire_outfit_wears',where:'user_id = ? AND outfit_id = ? AND actual_date >= ? AND actual_date <= ?',
      whereArgs:[userId,outfitId,first,day],orderBy:'actual_date DESC');
    if(rows.isEmpty) return const RepetitionCheck(isRepeated:false);
    final last=rows.first['actual_date'] as String;
    return RepetitionCheck(isRepeated:true,lastWornDate:last,repetitionCount:rows.length,message:'Last worn on $last');
  }
  @override
  Future<List<RecentlyWornGarment>> getRecentlyWorn({int limit=10}) async {
    final list=(await garments()).where((g)=>g.lastWornDate!=null).toList()..sort((a,b)=>b.lastWornDate!.compareTo(a.lastWornDate!));
    return list.take(limit).map((g)=>RecentlyWornGarment(garmentId:g.id,garmentName:g.name,mainCategory:g.mainCategory,
      primaryColor:g.primaryColor,thumbnailRef:g.displayImageRef,lastWornDate:g.lastWornDate,wearCount:g.wearCount)).toList();
  }
  @override
  Future<List<UnusedGarment>> getUnusedGarments({int daysThreshold=30}) async {
    final cutoff=DateTime.now().subtract(Duration(days:daysThreshold));
    return (await garments()).where((g)=>(g.lastWornDate??g.createdAt).isBefore(cutoff)).map((g)=>UnusedGarment(
      garmentId:g.id,garmentName:g.name,mainCategory:g.mainCategory,primaryColor:g.primaryColor,thumbnailRef:g.displayImageRef,
      lastWornDate:g.lastWornDate,wearCount:g.wearCount,statusCategory:g.lastWornDate==null?'NEVER_WORN':'UNUSED')).toList();
  }
  @override
  Future<WeatherContext> getWeather(DateTime date,{String location='Current Location',double? latitude,double? longitude}) async =>
      WeatherContext(location:location,date:_date(date),temperatureC:0,conditionCode:'UNAVAILABLE',conditionText:'Forecast unavailable',
        stylingSuggestion:'Live weather is not available offline.',isForecastAvailable:false,message:'Live weather is not available offline.');
}
