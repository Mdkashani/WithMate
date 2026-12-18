from pathlib import Path
import sys

root = Path(sys.argv[1])
(root / "lib/services").mkdir(parents=True, exist_ok=True)
(root / "test").mkdir(parents=True, exist_ok=True)

geo = r'''import 'dart:convert';
import 'package:flutter/services.dart' show rootBundle;
import 'package:latlong2/latlong.dart';

class TehranGeoArea {
  final String name;
  final int? districtNumber;
  /// Polygon -> rings -> points. GeoJSON [lng,lat] is converted to LatLng.
  final List<List<List<LatLng>>> polygons;
  const TehranGeoArea({required this.name, required this.districtNumber, required this.polygons});

  bool contains(double latitude, double longitude) {
    final point = LatLng(latitude, longitude);
    for (final polygon in polygons) {
      if (polygon.isEmpty || !_pointInRing(point, polygon.first)) continue;
      var inHole = false;
      for (var i = 1; i < polygon.length; i++) {
        if (_pointInRing(point, polygon[i])) { inHole = true; break; }
      }
      if (!inHole) return true;
    }
    return false;
  }

  LatLng get approximateCenter {
    final points = polygons.where((p) => p.isNotEmpty).expand((p) => p.first);
    var lat = 0.0, lng = 0.0, count = 0;
    for (final p in points) { lat += p.latitude; lng += p.longitude; count++; }
    return count == 0 ? const LatLng(35.6892, 51.3890) : LatLng(lat / count, lng / count);
  }
}

class TehranGeoMatch {
  final TehranGeoArea neighborhood;
  final int? districtNumber;
  final bool ambiguous;
  const TehranGeoMatch(this.neighborhood, this.districtNumber, this.ambiguous);
}

class TehranGeoService {
  TehranGeoService._(this.neighborhoods, this.districts);
  final List<TehranGeoArea> neighborhoods;
  final List<TehranGeoArea> districts;

  static Future<TehranGeoService> load() async => fromGeoJson(
    await rootBundle.loadString('assets/geo/tehran_neighborhoods_376.geojson'),
    await rootBundle.loadString('assets/geo/tehran_districts_22.geojson'),
  );

  static TehranGeoService fromGeoJson(String neighborhoodJson, String districtJson) {
    final n = _parse(neighborhoodJson, neighborhood: true);
    final d = _parse(districtJson, neighborhood: false);
    if (n.isEmpty || d.isEmpty) throw const FormatException('Tehran boundary data is incomplete');
    return TehranGeoService._(List.unmodifiable(n), List.unmodifiable(d));
  }

  List<TehranGeoArea> findByName(String raw) {
    final name = normalizeName(raw);
    if (name.isEmpty) return const [];
    return neighborhoods.where((a) => normalizeName(a.name) == name).toList(growable: false);
  }

  TehranGeoMatch? findAt(double lat, double lng) {
    if (!lat.isFinite || !lng.isFinite || lat < 34 || lat > 37 || lng < 49 || lng > 53) return null;
    final matches = neighborhoods.where((a) => a.contains(lat, lng)).toList(growable: false);
    if (matches.isEmpty) return null;
    return TehranGeoMatch(matches.first, matches.first.districtNumber, matches.length > 1);
  }

  static String normalizeName(String value) => value
      .replaceAll('ي', 'ی').replaceAll('ك', 'ک')
      .replaceAll(RegExp(r'[\u200c\s]+'), '').trim().toLowerCase();

  static List<TehranGeoArea> _parse(String raw, {required bool neighborhood}) {
    final decoded = jsonDecode(raw);
    if (decoded is! Map || decoded['type'] != 'FeatureCollection' || decoded['features'] is! List) {
      throw const FormatException('Invalid GeoJSON FeatureCollection');
    }
    final result = <TehranGeoArea>[];
    for (final f in decoded['features'] as List) {
      if (f is! Map || f['properties'] is! Map || f['geometry'] is! Map) continue;
      final props = f['properties'] as Map;
      final geometry = f['geometry'] as Map;
      final name = (props['name'] ?? '').toString().trim();
      final rawCoords = geometry['coordinates'];
      if (name.isEmpty || rawCoords is! List) continue;
      final type = geometry['type'];
      final rawPolygons = type == 'Polygon' ? [rawCoords] : type == 'MultiPolygon' ? rawCoords : const [];
      final polygons = <List<List<LatLng>>>[];
      for (final rawPolygon in rawPolygons) {
        if (rawPolygon is! List) continue;
        final rings = <List<LatLng>>[];
        for (final rawRing in rawPolygon) {
          if (rawRing is! List) continue;
          final ring = <LatLng>[];
          for (final pair in rawRing) {
            if (pair is List && pair.length >= 2 && pair[0] is num && pair[1] is num) {
              ring.add(LatLng((pair[1] as num).toDouble(), (pair[0] as num).toDouble()));
            }
          }
          if (ring.length >= 4) rings.add(List.unmodifiable(ring));
        }
        if (rings.isNotEmpty) polygons.add(List.unmodifiable(rings));
      }
      if (polygons.isEmpty) continue;
      int? district = neighborhood && props['district'] is num ? (props['district'] as num).toInt() : null;
      if (!neighborhood) {
        final m = RegExp(r'منطقه\s*(\d{1,2})').firstMatch(name);
        district = m == null ? (props['area'] is num ? (props['area'] as num).toInt() : null) : int.tryParse(m.group(1)!);
      }
      result.add(TehranGeoArea(name: name, districtNumber: district, polygons: List.unmodifiable(polygons)));
    }
    return result;
  }
}

bool _pointInRing(LatLng p, List<LatLng> ring) {
  if (ring.length < 4) return false;
  var inside = false;
  var j = ring.length - 1;
  for (var i = 0; i < ring.length; i++) {
    final a = ring[i], b = ring[j];
    if (_onSegment(p, a, b)) return true;
    if ((a.latitude > p.latitude) != (b.latitude > p.latitude)) {
      final x = (b.longitude - a.longitude) * (p.latitude - a.latitude) /
          (b.latitude - a.latitude) + a.longitude;
      if (p.longitude < x) inside = !inside;
    }
    j = i;
  }
  return inside;
}

bool _onSegment(LatLng p, LatLng a, LatLng b) {
  const e = 1e-9;
  final cross = (p.latitude - a.latitude) * (b.longitude - a.longitude) -
      (p.longitude - a.longitude) * (b.latitude - a.latitude);
  if (cross.abs() > e) return false;
  return p.longitude >= (a.longitude < b.longitude ? a.longitude : b.longitude) - e &&
      p.longitude <= (a.longitude > b.longitude ? a.longitude : b.longitude) + e &&
      p.latitude >= (a.latitude < b.latitude ? a.latitude : b.latitude) - e &&
      p.latitude <= (a.latitude > b.latitude ? a.latitude : b.latitude) + e;
}
'''
(root / "lib/services/tehran_geo_service.dart").write_text(geo, encoding="utf-8")

parser = r'''class MiareOfferTextParser {
  static String normalizeDigits(String input) {
    const fa = '۰۱۲۳۴۵۶۷۸۹', ar = '٠١٢٣٤٥٦٧٨٩';
    var s = input;
    for (var i = 0; i < 10; i++) { s = s.replaceAll(fa[i], '$i').replaceAll(ar[i], '$i'); }
    return s;
  }

  /// Countdown is deliberately distinct from route ETA.
  static int? acceptanceSeconds(Iterable<String> blocks) {
    for (final raw in blocks) {
      final text = normalizeDigits(raw).trim();
      if (RegExp(r'(رسیدن|تحویل|زمان مسیر|مدت مسیر|ETA)', caseSensitive: false).hasMatch(text)) continue;
      final explicit = RegExp(r'(مهلت|زمان باقی.?مانده|فرصت پذیرش|قبول تا|پذیرش تا)').hasMatch(text);
      final match = RegExp(r'(\d{1,2})\s*[:：]\s*(\d{2})').firstMatch(text);
      if (!explicit && !(match != null && text.trim() == match.group(0))) continue;
      if (match == null) continue;
      final mm = int.tryParse(match.group(1)!);
      final ss = int.tryParse(match.group(2)!);
      if (mm == null || ss == null || mm > 30 || ss > 59) continue;
      return mm * 60 + ss;
    }
    return null;
  }

  static List<String> destinations(String raw) => raw
      .replaceAll(RegExp(r'مسیر\s*[0-9۰-۹٠-٩]+\s*[:：،-]?'), '\n')
      .replaceAll('؛', '\n').replaceAll(';', '\n')
      .replaceAll('→', '\n').replaceAll('←', '\n')
      .split('\n').map((s) => s.trim()).where((s) => s.isNotEmpty).toSet().toList(growable: false);
}
'''
(root / "lib/services/miare_offer_text_parser.dart").write_text(parser, encoding="utf-8")

tests = r'''import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/tehran_geo_service.dart';
import 'package:withmate/services/miare_offer_text_parser.dart';

void main() {
  group('TehranGeoService', () {
    const n = ''' + "'''" + r'''{"type":"FeatureCollection","features":[
      {"type":"Feature","properties":{"name":"نمونه","district":13},"geometry":{"type":"Polygon","coordinates":[
        [[51,35],[52,35],[52,36],[51,36],[51,35]],
        [[51.2,35.2],[51.8,35.2],[51.8,35.8],[51.2,35.8],[51.2,35.2]]
      ]}},
      {"type":"Feature","properties":{"name":"چندبخشی","district":2},"geometry":{"type":"MultiPolygon","coordinates":[
        [[[50.9,35],[51.0,35],[51.0,35.1],[50.9,35.1],[50.9,35]]],
        [[[51.1,35],[51.2,35],[51.2,35.1],[51.1,35.1],[51.1,35]]]
      ]}}
    ]}''' + "'''" + r''';
    const d = """{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"name":"منطقه ۱۳","area":13},"geometry":{"type":"Polygon","coordinates":[[[51,35],[52,35],[52,36],[51,36],[51,35]]]}}]}""";
    late final TehranGeoService geo;
    setUpAll(() { geo = TehranGeoService.fromGeoJson(n, d); });

    test('matches interior and rejects exterior points', () {
      expect(geo.findAt(35.1, 51.1)?.neighborhood.name, 'نمونه');
      expect(geo.findAt(36.2, 51.1), isNull);
    });
    test('excludes polygon holes', () => expect(geo.findAt(35.5, 51.5), isNull));
    test('supports MultiPolygon islands', () => expect(geo.findAt(35.05, 50.95)?.neighborhood.name, 'چندبخشی'));
    test('returns municipal district metadata', () => expect(geo.findAt(35.1, 51.1)?.districtNumber, 13));
    test('normalizes Arabic/Persian characters and whitespace', () => expect(geo.findByName(' نمونه '), hasLength(1)));
  });

  group('MiareOfferTextParser', () {
    test('reads acceptance countdown', () => expect(MiareOfferTextParser.acceptanceSeconds(['مهلت پذیرش ۰۰:۲۵']), 25));
    test('does not confuse delivery ETA with acceptance countdown', () => expect(MiareOfferTextParser.acceptanceSeconds(['زمان رسیدن ۰۵:۳۰']), isNull));
    test('reads a standalone timer', () => expect(MiareOfferTextParser.acceptanceSeconds(['00:18']), 18));
    test('parses multi-stop route labels', () => expect(MiareOfferTextParser.destinations('مسیر ۱: الف\nمسیر ۲: ب'), ['الف', 'ب']));
  });
}
'''
(root / "test/miare_intelligence_test.dart").write_text(tests, encoding="utf-8")
print("Added TehranGeoService and MiareOfferTextParser with focused unit tests.")


# Connect named Miare areas to the daily map and compact floating mini-map.
def replace_once(path, old, new, label):
    p = root / path
    source = p.read_text(encoding="utf-8")
    if new in source: return
    if old not in source: raise SystemExit(f"Missing integration anchor: {label} ({path})")
    p.write_text(source.replace(old, new, 1), encoding="utf-8")

# A Miare zone may span multiple adjacent municipal neighborhoods.
p = root / "lib/services/tehran_geo_service.dart"
s = p.read_text(encoding="utf-8")
s = s.replace(
"""    return neighborhoods.where((a) => normalizeName(a.name) == name).toList(growable: false);""",
"""    return neighborhoods.where((a) {
      final candidate = normalizeName(a.name);
      return candidate == name || candidate.startsWith(name) || name.startsWith(candidate);
    }).toList(growable: false);"""
)
p.write_text(s, encoding="utf-8")

replace_once("lib/screens/daily_questions_screen.dart",
"""import '../services/work_area_service.dart';""",
"""import '../services/work_area_service.dart';
import '../services/tehran_geo_service.dart';
import 'package:flutter_overlay_window/flutter_overlay_window.dart';""",
"daily work-area geo imports")
replace_once("lib/screens/daily_questions_screen.dart",
"""  WorkAreaSelection? _resolvedWorkArea;
  bool _resolvingWorkArea = false;""",
"""  WorkAreaSelection? _resolvedWorkArea;
  List<NeshanPolygon> _workAreaPolygons = const [];
  bool _resolvingWorkArea = false;""",
"daily polygon state")
replace_once("lib/screens/daily_questions_screen.dart",
"""    try {
      final gps = await LocationService.getCurrentPosition();""",
"""    try {
      // Prefer a named Miare polygon; this is independent of the rider's GPS.
      try {
        final geo = await TehranGeoService.load();
        final areas = geo.findByName(requested);
        if (areas.isNotEmpty) {
          final polygons = <NeshanPolygon>[];
          var latSum = 0.0, lngSum = 0.0, count = 0, index = 0;
          for (final area in areas) {
            final center = area.approximateCenter;
            latSum += center.latitude; lngSum += center.longitude; count++;
            for (final polygon in area.polygons) {
              if (polygon.isEmpty || polygon.first.length < 4) continue;
              polygons.add(NeshanPolygon(
                id: 'miare-area-$index',
                coordinates: polygon.first,
                fillColor: AppColors.primaryTeal,
                fillOpacity: 0.18,
                strokeColor: AppColors.primaryTeal,
                strokeWidth: 2,
                strokeOpacity: 0.95,
              ));
              index++;
            }
          }
          if (count > 0 && polygons.isNotEmpty) {
            if (!mounted) return;
            setState(() {
              _resolvedWorkArea = WorkAreaSelection(
                name: requested, latitude: latSum / count, longitude: lngSum / count,
              );
              _workAreaPolygons = polygons;
            });
            return;
          }
        }
      } catch (_) {
        // Non-Tehran cities and unmatched Miare areas fall back to Neshan search.
      }
      final gps = await LocationService.getCurrentPosition();""",
"resolve Miare polygon before text geocoding")
replace_once("lib/screens/daily_questions_screen.dart",
"""onChanged: (_) => setState(() { _resolvedWorkArea = null; _workAreaError = null; }),""",
"""onChanged: (_) => setState(() {
                    _resolvedWorkArea = null; _workAreaPolygons = const []; _workAreaError = null;
                  }),""",
"clear stale selected polygon")
replace_once("lib/screens/daily_questions_screen.dart",
"""                          initialZoom: 14,
                        ),
                      ),""",
"""                          initialZoom: 14,
                          showCurrentLocationButton: false,
                          showPoi: false,
                        ),
                        polygons: _workAreaPolygons,
                      ),""",
"draw polygon in daily work-area preview")
replace_once("lib/screens/daily_questions_screen.dart",
"""    await AppSettingsService.setTodayWorkArea(
      name: _areaController.text.trim(),
      lat: workArea.latitude,
      lng: workArea.longitude,
    );""",
"""    await AppSettingsService.setTodayWorkArea(
      name: _areaController.text.trim(),
      lat: workArea.latitude,
      lng: workArea.longitude,
    );
    await FlutterOverlayWindow.shareData({
      'type': 'dailyWorkArea',
      'name': _areaController.text.trim(),
      'lat': workArea.latitude,
      'lng': workArea.longitude,
    });""",
"send daily work area to floating overlay")

replace_once("test/miare_intelligence_test.dart",
"""    test('does not infer capacity from an area name alone', () {""",
"""    test('does not mistake no-free-capacity text for available capacity', () {
      expect(
        MiareOfferTextParser.parseAreaCapacity(['منطقه پیروزی', 'ظرفیت آزاد ندارد'])?['capacityStatus'],
        'full',
      );
    });
    test('does not infer capacity from an area name alone', () {""",
"test full capacity status precedence")

print("Cleared stale area snapshots and labeled municipal boundaries as a fallback.")


# Declare the data passed from the overlay isolate on the expanded review.
replace_once("lib/overlay/profitability_overlay.dart",
"""  final String? insightBestArea;
  final double? pickupEtaMinutes;""",
"""  final String? insightBestArea;
  final String? workAreaName;
  final LatLng? workAreaCenter;
  final List<NeshanPolygon> workAreaPolygons;
  final String mapKey;
  final int? acceptanceSeconds;
  final bool offerAccepted, netCostConfigured;
  final String? additionalRouteDestination;
  final double? additionalRouteFare;
  final bool? workAreaMatch;
  final String? workAreaDetectedNeighborhood;
  final String? capacityStatus;
  final int? areaGuaranteeIncome, areaExtraIncome, areaMinimumFare;
  final List<String> freeShiftHours;
  final double? pickupEtaMinutes;""",
"expanded review Miare fields")
replace_once("lib/overlay/profitability_overlay.dart",
"""    required this.insightBestHour, required this.insightBestArea,
    required this.pickupEtaMinutes,""",
"""    required this.insightBestHour, required this.insightBestArea,
    required this.workAreaName, required this.workAreaCenter,
    required this.workAreaPolygons, required this.mapKey,
    required this.acceptanceSeconds, required this.offerAccepted, required this.netCostConfigured,
    required this.additionalRouteDestination, required this.additionalRouteFare,
    required this.workAreaMatch, required this.workAreaDetectedNeighborhood,
    required this.capacityStatus, required this.areaGuaranteeIncome,
    required this.areaExtraIncome, required this.areaMinimumFare, required this.freeShiftHours,
    required this.pickupEtaMinutes,""",
"expanded review Miare constructor")

# Pass lifecycle and capacity state from the expanded review to its profitability bubble.
replace_once("lib/overlay/profitability_overlay.dart",
"""                insightBestArea: insightBestArea, onReject: onReject,""",
"""                insightBestArea: insightBestArea,
                acceptanceSeconds: acceptanceSeconds,
                offerAccepted: offerAccepted,
                netCostConfigured: netCostConfigured,
                additionalRouteDestination: additionalRouteDestination,
                additionalRouteFare: additionalRouteFare,
                workAreaMatch: workAreaMatch,
                workAreaDetectedNeighborhood: workAreaDetectedNeighborhood,
                capacityStatus: capacityStatus,
                areaGuaranteeIncome: areaGuaranteeIncome,
                areaExtraIncome: areaExtraIncome,
                areaMinimumFare: areaMinimumFare,
                freeShiftHours: freeShiftHours,
                onReject: onReject,""",
"pass Miare fields into profitability bubble")

# Draw the selected work-area polygon on the Neshan mini-map in the expanded review.
replace_once("lib/overlay/profitability_overlay.dart",
"""              _OrderMiniMap(routePoints: routePoints, routeStatus: routeStatus),""",
"""              if (workAreaName != null) ...[
                const SizedBox(height: 8),
                Text('منطقه کاری امروز: ' + workAreaName!,
                  style: const TextStyle(color: Colors.white70, fontSize: 11)),
                const Text('مرز مرجع محله‌ها؛ مرز رسمی میاره هنوز تأیید نشده',
                  style: TextStyle(color: Colors.white38, fontSize: 8)),
                const SizedBox(height: 4),
                SizedBox(
                  height: 110,
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(10),
                    child: mapKey.isNotEmpty && workAreaCenter != null && workAreaPolygons.isNotEmpty
                        ? NeshanMap(
                            mapKey: mapKey,
                            config: NeshanMapConfig(
                              initialCenter: workAreaCenter!,
                              initialZoom: 12.8,
                              mapType: NeshanMapType.neshanVectorNight,
                              showPoi: false,
                              showTraffic: false,
                              showCurrentLocationButton: false,
                            ),
                            polygons: workAreaPolygons,
                          )
                        : Container(
                            color: const Color(0xFF122333),
                            alignment: Alignment.center,
                            child: const Text('مرز این محدوده در داده مرجع موجود نیست',
                              style: TextStyle(color: Colors.white54, fontSize: 9)),
                          ),
                  ),
                ),
              ],
              _OrderMiniMap(routePoints: routePoints, routeStatus: routeStatus),""",
"render Miare work-area polygon on mini-map")

# Keep the compact profitability bubble focused on offer analysis, not map ownership.
replace_once("lib/overlay/profitability_overlay.dart",
"""  final String? insightBestArea;
  // Always passed from the parent""",
"""  final String? insightBestArea;
  final int? acceptanceSeconds;
  final bool offerAccepted, netCostConfigured;
  final String? additionalRouteDestination;
  final double? additionalRouteFare;
  final bool? workAreaMatch;
  final String? workAreaDetectedNeighborhood;
  final String? capacityStatus;
  final int? areaGuaranteeIncome, areaExtraIncome, areaMinimumFare;
  final List<String> freeShiftHours;
  // Always passed from the parent""",
"profitability bubble Miare fields")
replace_once("lib/overlay/profitability_overlay.dart",
"""    this.insightBestArea,
    required this.onReject,""",
"""    this.insightBestArea,
    this.acceptanceSeconds,
    this.offerAccepted = false,
    this.netCostConfigured = false,
    this.additionalRouteDestination,
    this.additionalRouteFare,
    this.workAreaMatch,
    this.workAreaDetectedNeighborhood,
    this.capacityStatus,
    this.areaGuaranteeIncome,
    this.areaExtraIncome,
    this.areaMinimumFare,
    this.freeShiftHours = const [],
    required this.onReject,""",
"profitability bubble Miare constructor")

print("Added expanded-review polygon rendering and complete Miare overlay state wiring.")
