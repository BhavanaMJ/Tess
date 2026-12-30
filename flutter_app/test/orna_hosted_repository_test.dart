import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import 'package:tess/core/config/app_config.dart';
import 'package:tess/orna/data/remote/orna_hosted_repository.dart';
import 'test_helpers.dart';

class _Auth extends FakeAuthService {
  _Auth():super(initialAuthenticated:true);
  @override
  User? get currentUser => isAuthenticated ? User(id:'test-user',appMetadata:const {},
    userMetadata:const {},aud:'authenticated',createdAt:'2026-01-01T00:00:00Z') : null;
}

void main() {
  test('two hosted clients exchange catalogue edits and wear events via authenticated API', () async {
    final auth=_Auth();
    const config=AppConfig(supabaseUrl:'https://auth.example.invalid',supabaseAnonKey:'test',
      apiBaseUrl:'https://api.example.invalid',enableDebugTelemetry:false);
    final items=<String,Map<String,dynamic>>{};
    final wears=<Map<String,dynamic>>[];
    http.Client client()=>MockClient((req) async {
      expect(req.headers['Authorization']??req.headers['authorization'],'Bearer ${auth.mockToken}');
      final path=req.url.path.replaceFirst('/api/v1/orna','');
      final body=req.body.isEmpty?<String,dynamic>{}:Map<String,dynamic>.from(jsonDecode(req.body) as Map);
      http.Response json(Object? data,[int code=200])=>http.Response(jsonEncode(data),code,headers:{'content-type':'application/json'});
      if(path=='/items'&&req.method=='POST') {
        final id='item-${items.length+1}';
        items[id]={'id':id,'user_id':'test-user',...body,
          'created_at':'2026-01-01T00:00:00Z','updated_at':'2026-01-01T00:00:00Z','photos':[]};
        return json(items[id],201);
      }
      if(path=='/items') return json(items.values.toList());
      if(path=='/wear-history'&&req.method=='POST') {
        wears.add({'event_id':body['event_id'],'item_id':(body['item_ids'] as List).first,'item_name':'Ring',
          'worn_at':body['worn_at'],'created_at':body['worn_at'],'updated_at':body['worn_at']});
        return json(wears,201);
      }
      if(path=='/wear-history') return json(wears);
      if(path=='/items/item-1/photos/photo-1/content') return http.Response.bytes([255,216,255,224],200);
      if(path=='/items/item-1') {
        if(req.method=='PATCH') items['item-1']!.addAll(body);
        if(req.method=='DELETE') {items.remove('item-1');return http.Response('',204);}
        return items.containsKey('item-1')?json(items['item-1']):json({'detail':'missing'},404);
      }
      return json({'detail':'unexpected path'},404);
    });
    final a=OrnaHostedRepository(auth:auth,config:config,client:client());
    final b=OrnaHostedRepository(auth:auth,config:config,client:client());
    try {
      final created=await a.createItem(name:'Ring');
      expect((await b.listItems()).single.id,created.id);
      await b.updateItem(itemId:created.id,name:'Edited Ring');
      expect((await a.getItemById(created.id))!.name,'Edited Ring');
      items[created.id]!['photos']=[{'id':'photo-1','item_id':created.id,'created_at':'2026-01-01T00:00:00Z','sort_order':0}];
      final photo=(await a.getItemById(created.id))!.photos.single;
      expect(await File(photo.localPath).readAsBytes(),[255,216,255,224]);
      await a.recordWear([created.id]);
      expect((await b.listWearHistory()).single['item_id'],created.id);
      await b.deleteItem(created.id);
      expect(await a.getItemById(created.id),isNull);
      await auth.signOut();
      await expectLater(a.listItems(),throwsStateError);
      await a.closeHosted();
      expect(await File(photo.localPath).exists(),isFalse);
    } finally {await a.closeHosted();await b.closeHosted();}
  });
}
