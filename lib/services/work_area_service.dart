import 'dart:convert';
import 'package:flutter/services.dart';
import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:neshan_maps_flutter/map.dart';

class WorkAreaSelection {
  final String name;
  final int? districtNumber;
  final double latitude, longitude;
  final List<NeshanPolygon> polygons;
  const WorkAreaSelection({required this.name, required this.latitude, required this.longitude, required this.polygons, this.districtNumber});
}
class WorkAreaClassification {
  final String neighborhood;
  final int districtNumber;
  const WorkAreaClassification(this.neighborhood, this.districtNumber);
}
class _Boundary {
  final String name;
  final int district;
  final List<List<LatLng>> rings;
  const _Boundary(this.name, this.district, this.rings);
}
class WorkAreaService {
  static List<_Boundary>? _cache;
  static Future<List<_Boundary>>? _pending;
  static String _norm(String s) => s.replaceAll('ي','ی').replaceAll('ك','ک').replaceAll('\u200c','').replaceAllMapped(RegExp(r'[۰-۹]'), (m) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(m[0]!).toString()).replaceAll(RegExp(r'\s+'),'').replaceFirst(RegExp(r'^منطقه'),'');
  static Future<List<_Boundary>> _load() {
    if (_cache != null) return Future.value(_cache!);
    return _pending ??= () async {
      final decoded = jsonDecode(await rootBundle.loadString('assets/geo/tehran_neighborhoods.geojson')) as Map<String,dynamic>;
      final out = <_Boundary>[];
      for (final raw in decoded['features'] as List) {
        final props = raw['properties'] as Map, geom = raw['geometry'] as Map;
        final name = (props['name'] ?? '').toString().trim();
        final district = int.tryParse((props['mantaghe'] ?? '').toString());
        if (name.isEmpty || district == null || district < 1 || district > 22) continue;
        final coords = geom['coordinates'] as List;
        final polys = geom['type'] == 'Polygon' ? [coords] : (geom['type'] == 'MultiPolygon' ? coords : const []);
        for (final poly in polys) {
          final rings = <List<LatLng>>[];
          for (final rawRing in poly) {
            final ring = <LatLng>[];
            for (final point in rawRing) {
              final lng = (point[0] as num).toDouble(), lat = (point[1] as num).toDouble();
              if (lat >= 30 && lat <= 40 && lng >= 40 && lng <= 60) ring.add(LatLng(lat,lng));
            }
            if (ring.length >= 3) rings.add(ring);
          }
          if (rings.isNotEmpty) out.add(_Boundary(name,district,rings));
        }
      }
      if (out.length < 300) throw StateError('داده مرز محله‌های تهران ناقص است.');
      _cache = out; return out;
    }();
  }
  static Future<WorkAreaSelection?> resolve({required String name, required dynamic searchCenter, String cityContext = ''}) async {
    final q = _norm(name.trim());
    if (q.isEmpty) return null;
    final all = await _load();
    final m = RegExp(r'^(\d{1,2})$').firstMatch(q);
    List<_Boundary> matches;
    if (m != null) {
      final n = int.parse(m.group(1)!);
      if (n < 1 || n > 22) return null;
      matches = all.where((b)=>b.district==n).toList();
    } else {
      matches = all.where((b)=>_norm(b.name)==q).toList();
      if (matches.isEmpty) {\n        final partial = all.where((b)=>_norm(b.name).contains(q)).toList();\n        if (partial.length == 1) matches = partial;\n      }
    }
    if (matches.isEmpty) return null;
    final pts = matches.expand((b)=>b.rings.first).toList();
    final minLat=pts.map((p)=>p.latitude).reduce((a, b) => a < b ? a : b), maxLat=pts.map((p)=>p.latitude).reduce((a, b) => a > b ? a : b);
    final minLng=pts.map((p)=>p.longitude).reduce((a, b) => a < b ? a : b), maxLng=pts.map((p)=>p.longitude).reduce((a, b) => a > b ? a : b);
    final ds=matches.map((b)=>b.district).toSet();
    final polygons=<NeshanPolygon>[];
    for (var i=0;i<matches.length;i++) {
      polygons.add(NeshanPolygon(id:'work-area-$i',coordinates:matches[i].rings.first,fillColor:Colors.transparent,fillOpacity:0,strokeColor:Colors.white,strokeWidth:2,strokeOpacity:0.95));
    }
    return WorkAreaSelection(name:m!=null?'منطقه '+m.group(1)!:matches.first.name,districtNumber:ds.length==1?ds.first:null,latitude:(minLat+maxLat)/2,longitude:(minLng+maxLng)/2,polygons:polygons);
  }
  static bool _inside(double lat,double lng,List<LatLng> ring) {
    var inside=false;
    for(var i=0,j=ring.length-1;i<ring.length;j=i++) {
      final a=ring[i], b=ring[j];
      if(((a.latitude>lat)!=(b.latitude>lat)) && lng<(b.longitude-a.longitude)*(lat-a.latitude)/((b.latitude-a.latitude)==0?1e-15:(b.latitude-a.latitude))+a.longitude) inside=!inside;
    }
    return inside;
  }
  static Future<WorkAreaClassification?> classify(double lat,double lng) async {
    if(lat<30||lat>40||lng<40||lng>60) return null;
    for(final b in await _load()) {
      if(!_inside(lat,lng,b.rings.first)) continue;
      var hole=false;
      for(var i=1;i<b.rings.length;i++){if(_inside(lat,lng,b.rings[i])){hole=true;break;}}
      if(!hole) return WorkAreaClassification(b.name,b.district);
    }
    return null;
  }
  static Future<int> boundaryCount() async => (await _load()).length;
}
