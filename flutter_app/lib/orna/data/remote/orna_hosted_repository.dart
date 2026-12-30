import 'dart:io';
import 'dart:math';

import 'package:http/http.dart' as http;
import 'package:path/path.dart' as p;

import '../../../core/auth/auth_service.dart';
import '../../../core/config/app_config.dart';
import '../../../core/network/api_client.dart';
import '../../domain/models/orna_category.dart';
import '../../domain/models/orna_dashboard_summary.dart';
import '../../domain/models/orna_gemstone_details.dart';
import '../../domain/models/orna_item.dart';
import '../../domain/models/orna_metal_details.dart';
import '../../domain/models/orna_photo.dart';
import '../local/orna_database.dart';
import '../local/orna_local_repository.dart';

/// Online-only adapter for both TESS and standalone Orna. It does not import or
/// overwrite the existing local SQLite catalogue. The server is authoritative.
class OrnaHostedRepository extends OrnaLocalRepository {
  final AuthService auth;
  final AppConfig config;
  final http.Client _http;
  late final ApiClient _api;
  Directory? _photos;
  final Map<String,String> _cachedPaths = {};
  bool _closed = false;
  static const _prefix = '/api/v1/orna';

  OrnaHostedRepository({required this.auth, required this.config, http.Client? client})
      : _http = client ?? http.Client(),
        super(database: OrnaDatabase(), userId: auth.currentUser?.id ?? '') {
    final url = Uri.tryParse(config.apiBaseUrl);
    if (url == null || url.scheme != 'https' || url.host.isEmpty ||
        url.userInfo.isNotEmpty || url.hasQuery || url.hasFragment ||
        config.apiBaseUrl.endsWith('/')) {
      throw ArgumentError('Configure an HTTPS backend URL without a trailing slash.');
    }
    if (userId.isEmpty || !auth.isAuthenticated) throw StateError('Sign in to Orna first.');
    _api = ApiClient(config: config,authService:auth,httpClient:_http);
  }

  void _session() {
    if (_closed || !auth.isAuthenticated || auth.currentUser?.id != userId) {
      throw StateError('Orna session changed. Sign in again.');
    }
  }
  String _path(String id) => Uri.encodeComponent(id);
  Map<String,dynamic> _map(dynamic v) => Map<String,dynamic>.from(v as Map);
  List<Map<String,dynamic>> _list(dynamic v) => (v as List).map(_map).toList();

  Future<dynamic> _get(String path,{Map<String,String>? query}) async {
    _session();
    final result=await _api.get('$_prefix$path',queryParams:query);
    _session();
    return result;
  }
  Future<dynamic> _post(String path,Map<String,dynamic> body) async {
    _session();
    final result=await _api.post('$_prefix$path',body:body);
    _session();
    return result;
  }
  Future<dynamic> _patch(String path,Map<String,dynamic> body) async {
    _session();
    final result=await _api.patch('$_prefix$path',body:body);
    _session();
    return result;
  }
  Future<void> _delete(String path) async {
    _session();
    await _api.delete('$_prefix$path');
    _session();
  }
  void _owned(Map<String,dynamic> row) {
    if(row['user_id']!=userId) throw StateError('Server returned a different user catalogue.');
  }
  OrnaCategory _category(Map<String,dynamic> row) {
    _owned(row);
    return OrnaCategory.fromMap({...row,'is_default':row['is_default']==true?1:0});
  }

  @override
  Future<void> seedDefaultCategories() async { _session(); } // server seeds on list
  @override
  Future<List<OrnaCategory>> listCategories() async => _list(await _get('/categories')).map(_category).toList();
  @override
  Future<OrnaCategory> createCategory(String name,{String? iconName}) async =>
    _category(_map(await _post('/categories',{'name':name,'icon_name':iconName})));
  @override
  Future<OrnaCategory> updateCategory(String categoryId,String newName) async =>
    _category(_map(await _patch('/categories/${_path(categoryId)}',{'name':newName})));
  @override
  Future<void> deleteCategory(String categoryId)=>_delete('/categories/${_path(categoryId)}');

  Map<String,dynamic> _metal(OrnaMetalInput v)=>{'metal_type':v.metalType,'purity':v.purity,
    'weight_grams':v.weightGrams,'hallmark':v.hallmark,'finish':v.finish,'notes':v.notes};
  Map<String,dynamic> _gem(OrnaGemstoneInput v)=>{'stone_type':v.stoneType,'cut':v.cut,'carat_weight':v.caratWeight,
    'color':v.color,'clarity':v.clarity,'stone_count':v.stoneCount,'setting':v.setting,'notes':v.notes};

  Future<String> _photoPath(String itemId,String photoId) async {
    _session();
    final key='$itemId/$photoId';
    final cached=_cachedPaths[key];
    if(cached!=null && await File(cached).exists()) return cached;
    final token=await auth.getAccessToken();
    if(token==null||token.isEmpty) throw StateError('Orna session expired.');
    _session();
    final uri=Uri.parse('${config.apiBaseUrl}$_prefix/items/${_path(itemId)}/photos/${_path(photoId)}/content');
    final request=http.Request('GET',uri)..followRedirects=false;
    request.headers['Authorization']='Bearer $token';
    final res=await _http.send(request).timeout(config.timeout);
    if(res.statusCode!=200) throw ApiException(statusCode:res.statusCode,message:'Private photo unavailable.');
    final bytes=<int>[];
    await for(final chunk in res.stream.timeout(config.timeout)) {
      bytes.addAll(chunk);
      if(bytes.length>25*1024*1024) throw StateError('Photo exceeds size limit.');
    }
    _session();
    _photos ??= await Directory.systemTemp.createTemp('orna-private-');
    _session();
    final file=File(p.join(_photos!.path,'photo-${Random.secure().nextInt(1<<32)}'));
    await file.writeAsBytes(bytes,flush:true);
    _session();
    return _cachedPaths[key]=file.path;
  }
  Future<OrnaItem> _item(Map<String,dynamic> row) async {
    _owned(row);
    final id=row['id'] as String;
    final photos=<OrnaPhoto>[];
    for(final photo in _list(row['photos']??[])) {
      final pid=photo['id'] as String;
      final local=await _photoPath(id,pid);
      photos.add(OrnaPhoto.fromMap({...photo,'user_id':userId,'local_path':local}));
    }
    final metal=row['metal_details']==null?null:OrnaMetalDetails.fromMap({..._map(row['metal_details']),'user_id':userId});
    final gems=_list(row['gemstone_details']??[]).map((g)=>OrnaGemstoneDetails.fromMap({...g,'user_id':userId})).toList();
    return OrnaItem.fromMap({...row,'is_deleted':0},photos:photos,metalDetails:metal,gemstoneDetails:gems);
  }
  @override
  Future<List<OrnaItem>> listItems({String? categoryId}) async {
    final rows=_list(await _get('/items',query:categoryId==null?null:{'category_id':categoryId}));
    final result=<OrnaItem>[];
    for(final row in rows) {result.add(await _item(row));}
    return result;
  }
  @override
  Future<OrnaItem?> getItemById(String itemId) async {
    try {return await _item(_map(await _get('/items/${_path(itemId)}')));}
    on ApiException catch(e) {if(e.statusCode==404) return null;rethrow;}
  }

  Future<void> _validatePhotos(List<String> paths) async {
    for(final path in paths) {
      final file=File(path);
      if(!['.jpg','.jpeg','.png','.webp'].contains(p.extension(path).toLowerCase()) ||
          !await file.exists() || await file.length()>25*1024*1024 || await file.length()==0) {
        throw ArgumentError('Use a nonempty JPG, PNG or WebP photo of at most 25 MB.');
      }
    }
  }

  Future<void> _uploads(String itemId,List<String> paths) async {
    for(final path in paths) {
      _session();
      await _api.postMultipart('$_prefix/items/${_path(itemId)}/photos',
        fileBytes:await File(path).readAsBytes(),filename:p.basename(path),fieldName:'file');
      _session();
    }
  }
  @override
  Future<OrnaItem> createItem({required String name,String? categoryId,String? notes,String? purchaseDate,String? purchasePrice,
    String? estimatedValue,List<String> photoSourcePaths=const [],OrnaMetalInput? metalDetails,List<OrnaGemstoneInput> gemstoneDetails=const []}) async {
    await _validatePhotos(photoSourcePaths);
    final row=_map(await _post('/items',{'name':name,'category_id':categoryId,'notes':notes,'purchase_date':purchaseDate,
      'purchase_price':purchasePrice,'estimated_value':estimatedValue,'metal_details':metalDetails==null?null:_metal(metalDetails),
      'gemstone_details':gemstoneDetails.map(_gem).toList()}));
    final id=row['id'] as String;
    try {await _uploads(id,photoSourcePaths);}
    catch(_) {throw const OrnaValidationException('Item saved on the server, but photo upload was interrupted. Open the saved item to add photos; do not create it again.');}
    return (await getItemById(id))!;
  }
  @override
  Future<OrnaItem> updateItem({required String itemId,required String name,String? categoryId,String? notes,String? purchaseDate,
    String? purchasePrice,String? estimatedValue,List<String> newPhotoSourcePaths=const [],List<String> removePhotoIds=const [],
    bool clearMetalDetails=false,OrnaMetalInput? metalDetails,bool replaceGemstones=false,List<OrnaGemstoneInput> gemstoneDetails=const []}) async {
    await _validatePhotos(newPhotoSourcePaths);
    await _patch('/items/${_path(itemId)}',{'name':name,'category_id':categoryId,'notes':notes,'purchase_date':purchaseDate,
      'purchase_price':purchasePrice,'estimated_value':estimatedValue,'clear_metal_details':clearMetalDetails,
      'metal_details':metalDetails==null?null:_metal(metalDetails),'replace_gemstones':replaceGemstones,'gemstone_details':gemstoneDetails.map(_gem).toList()});
    try {
      await _uploads(itemId,newPhotoSourcePaths);
      for(final photo in removePhotoIds) {
        await _delete('/items/${_path(itemId)}/photos/${_path(photo)}');
        final path=_cachedPaths.remove('$itemId/$photo');
        if(path!=null&&await File(path).exists()) await File(path).delete();
      }
    } catch(_) {throw const OrnaValidationException('Item metadata saved; photo changes were interrupted. Reload the item before retrying.');}
    return (await getItemById(itemId))!;
  }

  @override
  Future<void> deleteItem(String itemId)=>_delete('/items/${_path(itemId)}');
  @override
  Future<void> recordWear(List<String> itemIds,{DateTime? wornAt}) async {
    final id='wear-${DateTime.now().microsecondsSinceEpoch}-${Random.secure().nextInt(1<<32)}';
    await _post('/wear-history',{'event_id':id,'item_ids':itemIds.toSet().toList(),'worn_at':(wornAt??DateTime.now()).toUtc().toIso8601String()});
  }
  @override
  Future<List<Map<String,Object?>>> listWearHistory({String? itemId}) async =>
    _list(await _get('/wear-history',query:itemId==null?null:{'item_id':itemId}));
  @override
  Future<void> updateWearDate(String eventId,DateTime date) async {
    await _patch('/wear-history/${_path(eventId)}',{'worn_at':date.toUtc().toIso8601String()});
  }
  @override
  Future<void> undoWear(String eventId)=>_delete('/wear-history/${_path(eventId)}');
  @override
  Future<OrnaDashboardSummary> getDashboardSummary() async {
    final row=_map(await _get('/dashboard'));
    final recent=(await listItems()).take(5).toList();
    return OrnaDashboardSummary(totalItems:row['total_items'] as int,
      categoryCounts:_list(row['category_counts']).map((c)=>OrnaCategoryCount(categoryId:c['category_id'] as String?,categoryName:c['category_name'] as String,count:c['count'] as int)).toList(),
      itemsWithPurchasePriceCount:row['items_with_purchase_price_count'] as int,totalPurchaseValue:row['total_purchase_value'] as String?,
      itemsWithEstimatedValueCount:row['items_with_estimated_value_count'] as int,totalEstimatedValue:row['total_estimated_value'] as String?,
      metalSummaries:_list(row['metal_summaries']).map((m)=>OrnaMetalSummary(metalType:m['metal_type'] as String,itemCount:m['item_count'] as int,totalWeightGrams:(m['total_weight_grams'] as num?)?.toDouble())).toList(),
      itemsWithPhotosCount:row['items_with_photos_count'] as int,itemsWithGemstonesCount:row['items_with_gemstones_count'] as int,recentItems:recent);
  }
  Future<void> closeHosted() async {
    if (_closed) return;
    _closed=true;
    _http.close();
    final dir=_photos;
    if(dir!=null&&await dir.exists()) await dir.delete(recursive:true);
    _cachedPaths.clear();
  }
}
