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

replace_once("lib/overlay/profitability_overlay.dart",
"""import 'package:neshan_maps_flutter/map.dart';""",
"""import 'package:neshan_maps_flutter/map.dart';
import '../services/tehran_geo_service.dart';""",
"overlay map imports")
replace_once("lib/overlay/profitability_overlay.dart",
"""  String _localeCode = 'fa';""",
"""  String _localeCode = 'fa';
  static const _mapKey = String.fromEnvironment('NESHAN_WEB_MAP_KEY');
  String? _workAreaName;
  LatLng? _workAreaCenter;
  List<NeshanPolygon> _workAreaPolygons = const [];""",
"overlay area state")
replace_once("lib/overlay/profitability_overlay.dart",
"""      case 'hourlyGoal':""",
"""      case 'dailyWorkArea':
        _loadDailyWorkArea(data!);
        break;
      case 'hourlyGoal':""",
"receive selected work area")
replace_once("lib/overlay/profitability_overlay.dart",
"""  double? _parseNumber(String? raw) {""",
"""  Future<void> _loadDailyWorkArea(Map<String, dynamic> data) async {
    final name = data['name']?.toString().trim() ?? '';
    final lat = (data['lat'] as num?)?.toDouble();
    final lng = (data['lng'] as num?)?.toDouble();
    if (name.isEmpty) return;
    try {
      final geo = await TehranGeoService.load();
      final areas = geo.findByName(name);
      final polygons = <NeshanPolygon>[];
      var latSum = 0.0, lngSum = 0.0, count = 0, index = 0;
      for (final area in areas) {
        final center = area.approximateCenter;
        latSum += center.latitude; lngSum += center.longitude; count++;
        for (final polygon in area.polygons) {
          if (polygon.isEmpty || polygon.first.length < 4) continue;
          polygons.add(NeshanPolygon(
            id: 'overlay-area-$index',
            coordinates: polygon.first,
            fillColor: AppColors.primaryTeal,
            fillOpacity: 0.18,
            strokeColor: AppColors.primaryTeal,
            strokeWidth: 2,
          ));
          index++;
        }
      }
      if (!mounted) return;
      setState(() {
        _workAreaName = name;
        _workAreaCenter = count > 0
            ? LatLng(latSum / count, lngSum / count)
            : (lat != null && lng != null ? LatLng(lat, lng) : null);
        _workAreaPolygons = polygons;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _workAreaName = name;
        _workAreaCenter = lat != null && lng != null ? LatLng(lat, lng) : null;
        _workAreaPolygons = const [];
      });
    }
  }

  double? _parseNumber(String? raw) {""",
"load polygon in overlay isolate")
replace_once("lib/overlay/profitability_overlay.dart",
"""insightBestArea: _insightBestArea,""",
"""insightBestArea: _insightBestArea,
                workAreaName: _workAreaName,
                workAreaCenter: _workAreaCenter,
                workAreaPolygons: _workAreaPolygons,
                mapKey: _mapKey,""",
"pass area to expanded review")

print("Integrated polygon-backed daily selection and compact Neshan mini-map.")


# Parse the acceptance deadline from the same accessibility snapshot as the offer.
replace_once("lib/main.dart",
"""import 'services/trip_stop_parser.dart';""",
"""import 'services/trip_stop_parser.dart';
import 'services/miare_offer_text_parser.dart';""",
"import Miare countdown parser")
replace_once("lib/main.dart",
"""        destinations: TripStopParser.parse(result['destination']),
        fare: result['fare'],""",
"""        destinations: TripStopParser.parse(result['destination']),
        acceptanceSeconds: MiareOfferTextParser.acceptanceSeconds(blocks.map((b) => b.text)),
        fare: result['fare'],""",
"pass acceptance deadline into offer pipeline")
replace_once("lib/main.dart",
"""  List<String>? destinations,
  required String? fare,
}) async {""",
"""  List<String>? destinations,
  int? acceptanceSeconds,
  required String? fare,
}) async {""",
"acceptance deadline pipeline argument")
replace_once("lib/main.dart",
"""    'destinations': stops, 'fare': fare, 'routeStatus': 'calculating',""",
"""    'destinations': stops, 'fare': fare, 'acceptanceSeconds': acceptanceSeconds,
    'routeStatus': 'calculating',""",
"send acceptance deadline while calculating")
replace_once("lib/main.dart",
"""    'destinations': orderedDestinationTexts, 'fare': fare, ...routeInfo,""",
"""    'destinations': orderedDestinationTexts, 'fare': fare,
    'acceptanceSeconds': acceptanceSeconds, ...routeInfo,""",
"send acceptance deadline with route result")

replace_once("lib/overlay/profitability_overlay.dart",
"""  List<NeshanPolygon> _workAreaPolygons = const [];""",
"""  List<NeshanPolygon> _workAreaPolygons = const [];
  int? _acceptanceSeconds;
  Timer? _acceptanceTimer;""",
"countdown state")
replace_once("lib/overlay/profitability_overlay.dart",
"""          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _rank = null; // a new offer is showing - clear any previous trip's medal
        });
        break;""",
"""          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _rank = null;
        });
        _startAcceptanceCountdown((data['acceptanceSeconds'] as num?)?.toInt());
        break;""",
"start countdown on new offer")
replace_once("lib/overlay/profitability_overlay.dart",
"""          _rank = TripRank.values.firstWhere(
            (r) => r.key == data!['rank'],
            orElse: () => TripRank.silver,
          );
        });
        break;""",
"""          _rank = TripRank.values.firstWhere(
            (r) => r.key == data!['rank'],
            orElse: () => TripRank.silver,
          );
          _acceptanceSeconds = null;
        });
        _acceptanceTimer?.cancel();
        break;""",
"stop countdown after offer is ranked")
replace_once("lib/overlay/profitability_overlay.dart",
"""  double? _parseNumber(String? raw) {""",
"""  void _startAcceptanceCountdown(int? seconds) {
    _acceptanceTimer?.cancel();
    if (seconds == null || seconds < 0 || seconds > 1800) {
      setState(() => _acceptanceSeconds = null);
      return;
    }
    setState(() => _acceptanceSeconds = seconds);
    _acceptanceTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (!mounted) { timer.cancel(); return; }
      final current = _acceptanceSeconds ?? 0;
      if (current <= 1) {
        timer.cancel();
        setState(() => _acceptanceSeconds = 0);
      } else {
        setState(() => _acceptanceSeconds = current - 1);
      }
    });
  }

  double? _parseNumber(String? raw) {""",
"count down acceptance deadline")
replace_once("lib/overlay/profitability_overlay.dart",
"""    _sub?.cancel();
    super.dispose();""",
"""    _sub?.cancel();
    _acceptanceTimer?.cancel();
    super.dispose();""",
"dispose countdown timer")
replace_once("lib/overlay/profitability_overlay.dart",
"""                    rank: _rank,""",
"""                    acceptanceSeconds: _acceptanceSeconds,
                    rank: _rank,""",
"pass countdown to bubble")
replace_once("lib/overlay/profitability_overlay.dart",
"""  final TripRank? rank;""",
"""  final int? acceptanceSeconds;
  final TripRank? rank;""",
"bubble countdown field")
replace_once("lib/overlay/profitability_overlay.dart",
"""    required this.rank,""",
"""    this.acceptanceSeconds,
    required this.rank,""",
"bubble countdown constructor")
replace_once("lib/overlay/profitability_overlay.dart",
"""          if (hasData) ...[
            const SizedBox(height: 4),""",
"""          if (acceptanceSeconds != null) ...[
            const SizedBox(height: 3),
            Text(
              acceptanceSeconds == 0
                  ? 'مهلت پذیرش تمام شد'
                  : 'مهلت پذیرش: ' + (acceptanceSeconds! ~/ 60).toString().padLeft(2, '0') + ':' + (acceptanceSeconds! % 60).toString().padLeft(2, '0'),
              style: TextStyle(
                color: acceptanceSeconds! <= 10 ? AppColors.errorRed : AppColors.accentOrange,
                fontSize: 10, fontWeight: FontWeight.bold,
              ),
            ),
          ],
          if (hasData) ...[
            const SizedBox(height: 4),""",
"display acceptance countdown in bubble")

print("Integrated acceptance-deadline extraction and a live countdown in the floating bubble.")


# Persist offer lifecycle events without changing any Hive TypeAdapter schema.
replace_once("lib/services/app_settings_service.dart",
"""  // ---- Current trip destination (real, geocoded from an accessibility-""",
"""  static List<Map<String, dynamic>> miareOfferHistory() {
    final raw = _box.get('miareOfferHistory');
    if (raw is! List) return const [];
    return raw.whereType<Map>().map((v) => Map<String, dynamic>.from(v)).toList(growable: false);
  }

  static Future<void> recordMiareOffer({
    required String id, required String status,
    String? origin, String? destination, List<String>? destinations,
    String? fare, String? reason,
  }) async {
    final events = miareOfferHistory().map((v) => Map<String, dynamic>.from(v)).toList();
    final index = events.indexWhere((v) => v['id'] == id);
    final now = DateTime.now().toIso8601String();
    final update = <String, dynamic>{
      'id': id, 'status': status, 'updatedAt': now,
      if (origin != null) 'origin': origin,
      if (destination != null) 'destination': destination,
      if (destinations != null) 'destinations': destinations,
      if (fare != null) 'fare': fare,
      if (reason != null) 'reason': reason,
    };
    if (index >= 0) {
      events[index] = {...events[index], ...update};
    } else {
      events.add({'createdAt': now, ...update});
    }
    if (events.length > 300) events.removeRange(0, events.length - 300);
    await _box.put('miareOfferHistory', events);
  }

  static Future<void> updateLatestMiareOfferStatus({
    required String id, required String status, String? reason,
  }) async {
    if (id.isEmpty) return;
    await recordMiareOffer(id: id, status: status, reason: reason);
  }

  // ---- Current trip destination (real, geocoded from an accessibility-""",
"persist Miare offer lifecycle history")

# The analysis medal is not proof of acceptance. Hold the candidate Trip until
# Miare confirms completion; rejection clears it and remains in RejectedTrip.
replace_once("lib/services/trip_session_service.dart",
"""  String? _destinationText;""",
"""  String? _destinationText;
  Trip? _pendingDirectTrip;
  bool _directOfferCompleted = false;""",
"pending direct offer lifecycle fields")
replace_once("lib/services/trip_session_service.dart",
"""  void beginDirectOffer({required String originText, required String fareText}) {
    final fare = TripOfferCalculator.parseFare(fareText);""",
"""  void beginDirectOffer({required String originText, required String fareText}) {
    _pendingDirectTrip = null;
    _directOfferCompleted = false;
    final fare = TripOfferCalculator.parseFare(fareText);""",
"reset pending offer on new offer")
replace_once("lib/services/trip_session_service.dart",
"""    await DatabaseService.addTrip(trip);
    _tripRankedController.add(trip);
    _reset();""",
"""    _pendingDirectTrip = trip;
    _tripRankedController.add(trip);
    if (_directOfferCompleted) await completeDirectOffer();""",
"defer direct trip persistence until completion")
replace_once("lib/services/trip_session_service.dart",
"""  static String _normalizeDigits(String input) {""",
"""  void acceptDirectOffer() {
  }

  Future<void> completeDirectOffer() async {
    _directOfferCompleted = true;
    final trip = _pendingDirectTrip;
    if (trip == null) return;
    await DatabaseService.addTrip(trip);
    _pendingDirectTrip = null;
    _reset();
  }

  static String _normalizeDigits(String input) {""",
"add accepted and completed lifecycle methods")
replace_once("lib/services/trip_session_service.dart",
"""  void _reset() {
    _phase = _SessionPhase.idle;""",
"""  void _reset() {
    _pendingDirectTrip = null;
    _directOfferCompleted = false;
    _phase = _SessionPhase.idle;""",
"clear pending direct trip after final status")

# Add status heuristics only for explicit Miare delivery-progress labels.
replace_once("lib/services/miare_offer_text_parser.dart",
"""  static List<String> destinations(String raw) => raw""",
"""  static String? detectStatus(Iterable<String> blocks) {
    final text = normalizeDigits(blocks.join(' ')).replaceAll(RegExp(r'\s+'), ' ');
    if (RegExp(r'(سفر با موفقیت تحویل شد|تحویل نهایی انجام شد|پایان سفر|اتمام سفر|تحویل شد)').hasMatch(text)) {
      return 'completed';
    }
    if (RegExp(r'(رسیدم به مبدأ|رسیدم به مبدا|در مسیر فروشگاه|حرکت به سمت مبدأ|حرکت به سمت مبدا|سفر در حال انجام)').hasMatch(text)) {
      return 'accepted';
    }
    return null;
  }

  static List<String> destinations(String raw) => raw""",
"detect Miare accepted and completed states")

# Add one active offer id in the accessibility/background isolate.
replace_once("lib/main.dart",
"""String? _lastOfferFingerprint;""",
"""String? _activeMiareOfferId;
String? _lastOfferFingerprint;""",
"active Miare offer id")
replace_once("lib/main.dart",
"""  if (appPackage == neshanPackage) {
      // Neshan itself:""",
"""  if (appPackage == neshanPackage) {
      // Neshan itself:""",
"keep Neshan parsing anchor")
replace_once("lib/main.dart",
"""    if (learning.isLearned(appPackage)) {""",
"""    if (appPackage == 'ir.miare.courier') {
      final status = MiareOfferTextParser.detectStatus(blocks.map((b) => b.text));
      if (status != null && _activeMiareOfferId != null) {
        await AppSettingsService.updateLatestMiareOfferStatus(
          id: _activeMiareOfferId!, status: status,
        );
        if (status == 'accepted') {
          FlutterOverlayWindow.shareData({'type': 'offerAccepted'});
        } else if (status == 'completed') {
          await TripSessionService.instance.completeDirectOffer();
          FlutterOverlayWindow.shareData({'type': 'offerCompleted'});
        }
        return;
      }
    }

    if (learning.isLearned(appPackage)) {""",
"track Miare acceptance and completion from screen transitions")
replace_once("lib/main.dart",
"""  _lastOfferFingerprint = fingerprint;
  _lastOfferProcessedAt = now;""",
"""  _lastOfferFingerprint = fingerprint;
  _lastOfferProcessedAt = now;
  _activeMiareOfferId = now.microsecondsSinceEpoch.toString();
  await AppSettingsService.recordMiareOffer(
    id: _activeMiareOfferId!,
    status: 'offered',
    origin: origin,
    destination: label,
    destinations: stops,
    fare: fare,
  );""",
"record incoming Miare offer")
replace_once("lib/main.dart",
"""      case 'rejectOffer':
        _offerGeneration++;
        TripSessionService.instance.rejectCurrentOffer(data['reason'] as String);
        break;""",
"""      case 'rejectOffer':
        _offerGeneration++;
        if (_activeMiareOfferId != null) {
          AppSettingsService.updateLatestMiareOfferStatus(
            id: _activeMiareOfferId!, status: 'rejected',
            reason: data['reason'] as String?,
          );
        }
        TripSessionService.instance.rejectCurrentOffer(data['reason'] as String);
        break;""",
"record rejected Miare offer")

# Keep the countdown and quick-reject active after analysis; only acceptance
# ends the acceptance timer. Analysis rank is not an accepted trip.
replace_once("lib/overlay/profitability_overlay.dart",
"""          _acceptanceSeconds = null;
        });
        _acceptanceTimer?.cancel();
        break;""",
"""        });
        break;""",
"do not stop acceptance timer when analysis finishes")
replace_once("lib/overlay/profitability_overlay.dart",
"""  bool _showRejectReasons = false;""",
"""  bool _showRejectReasons = false;
  bool _offerAccepted = false;""",
"overlay acceptance state")
replace_once("lib/overlay/profitability_overlay.dart",
"""          _rank = null;
        });
        _startAcceptanceCountdown""",
"""          _rank = null;
          _offerAccepted = false;
        });
        _startAcceptanceCountdown""",
"reset acceptance state for new offer")
replace_once("lib/overlay/profitability_overlay.dart",
"""      case 'dailyWorkArea':""",
"""      case 'offerAccepted':
        _acceptanceTimer?.cancel();
        setState(() { _offerAccepted = true; _acceptanceSeconds = null; });
        break;
      case 'offerCompleted':
        _acceptanceTimer?.cancel();
        setState(() {
          _destination = null; _fare = null; _etaMinutes = null;
          _distanceKm = null; _rank = null; _acceptanceSeconds = null;
          _offerAccepted = false;
        });
        break;
      case 'dailyWorkArea':""",
"receive accepted and completed offer state")
replace_once("lib/overlay/profitability_overlay.dart",
"""                    acceptanceSeconds: _acceptanceSeconds,
                    rank: _rank,""",
"""                    acceptanceSeconds: _acceptanceSeconds,
                    offerAccepted: _offerAccepted,
                    rank: _rank,""",
"pass accepted status to bubble")
replace_once("lib/overlay/profitability_overlay.dart",
"""  final int? acceptanceSeconds;
  final TripRank? rank;""",
"""  final int? acceptanceSeconds;
  final bool offerAccepted;
  final TripRank? rank;""",
"bubble accepted field")
replace_once("lib/overlay/profitability_overlay.dart",
"""    this.acceptanceSeconds,
    required this.rank,""",
"""    this.acceptanceSeconds,
    this.offerAccepted = false,
    required this.rank,""",
"bubble accepted constructor")
replace_once("lib/overlay/profitability_overlay.dart",
"""              if (hasData && rank == null)""",
"""              if (hasData && !offerAccepted && additionalRouteDestination == null && additionalRouteFare == null)""",
"keep quick reject visible until accepted")

print("Added local offer history and deferred completed-trip persistence until Miare completion.")


# Keep the mini-map within the floating card and stop its timer on explicit rejection.
replace_once("lib/overlay/profitability_overlay.dart",
"""      _showRejectReasons = false;
      _destination = null;""",
"""      _acceptanceTimer?.cancel();
      _showRejectReasons = false;
      _offerAccepted = false;
      _acceptanceSeconds = null;
      _destination = null;""",
"clear countdown after rejection")
replace_once("lib/overlay/profitability_overlay.dart",
"""      width: 190,
      padding: const EdgeInsets.all(AppSpacing.sm),""",
"""      width: 220,
      padding: const EdgeInsets.all(AppSpacing.sm),""",
"fit mini-map inside floating bubble")

# A missing hourly target prevents a recommendation, not recording a completed trip.
replace_once("lib/services/trip_session_service.dart",
"""    if (_phase == _SessionPhase.idle || fare == null || goal <= 0 || !goal.isFinite) return;""",
"""    if (_phase == _SessionPhase.idle || fare == null || !goal.isFinite) return;""",
"allow completed-trip tracking before goal configuration")
replace_once("lib/main.dart",
"""  if (goal <= 0 || !goal.isFinite) {""",
"""  if (!goal.isFinite) {""",
"do not discard completed trip tracking when hourly goal is unset")

replace_once("test/miare_intelligence_test.dart",
"""  group('MiareOfferTextParser', () {
    test('reads acceptance countdown',""",
"""  group('MiareOfferTextParser', () {
    test('detects an accepted Miare trip screen', () {
      expect(MiareOfferTextParser.detectStatus(['در مسیر فروشگاه']), 'accepted');
    });
    test('detects a completed Miare trip screen', () {
      expect(MiareOfferTextParser.detectStatus(['سفر با موفقیت تحویل شد']), 'completed');
    });
    test('does not classify a plain offer as accepted', () {
      expect(MiareOfferTextParser.detectStatus(['برم تحویل بدهم', 'مهلت پذیرش ۰۰:۲۵']), isNull);
    });
    test('reads acceptance countdown',""",
"test Miare lifecycle status parsing")

print("Hardened lifecycle handling, timer cleanup, and the compact bubble layout.")


# Compare the rider's real GPS with the selected morning Miare area, without
# ever replacing the chosen area with GPS-derived location.
replace_once("lib/services/tehran_geo_service.dart",
"""  TehranGeoMatch? findAt(double lat, double lng) {""",
"""  bool isInsideNamedArea(String name, double lat, double lng) =>
      findByName(name).any((area) => area.contains(lat, lng));

  TehranGeoMatch? findAt(double lat, double lng) {""",
"named area point-in-polygon comparison")

replace_once("lib/services/trip_session_service.dart",
"""      area: originText + ' → ' + destinationText,""",
"""      area: AppSettingsService.todayWorkAreaName() ?? originText,""",
"store selected work area as trip analytics area")

replace_once("lib/services/app_settings_service.dart",
"""    String? fare, String? reason,
  }) async {""",
"""    String? fare, String? reason, String? area,
  }) async {""",
"offer history area field")
replace_once("lib/services/app_settings_service.dart",
"""      if (fare != null) 'fare': fare,
      if (reason != null) 'reason': reason,""",
"""      if (fare != null) 'fare': fare,
      if (reason != null) 'reason': reason,
      if (area != null) 'area': area,""",
"persist selected work area in offer history")
replace_once("lib/main.dart",
"""    fare: fare,
  );""",
"""    fare: fare,
    area: AppSettingsService.todayWorkAreaName(),
  );""",
"record selected area with offer history")

# Route/offer calculations still use the real GPS for pickup distance. This
# separate check only classifies whether that GPS fix lies inside the selected
# Miare work-area polygon.
replace_once("lib/main.dart",
"""String? _lastOfferFingerprint;""",
"""String? _lastOfferFingerprint;""",
"keep offer fingerprint anchor")
replace_once("lib/main.dart",
"""  if (generation != _offerGeneration) return;
  final orderedDestinationTexts = (routeInfo['orderedDestinations'] as List?)""",
"""  if (generation != _offerGeneration) return;
  routeInfo.addAll(await _evaluateSelectedWorkAreaGps());
  final orderedDestinationTexts = (routeInfo['orderedDestinations'] as List?)""",
"add independent selected-area GPS comparison")
replace_once("lib/main.dart",
"""/// Resolves every stop in the given order and requests each real Neshan leg.""",
"""Future<Map<String, dynamic>> _evaluateSelectedWorkAreaGps() async {
  final selectedName = AppSettingsService.todayWorkAreaName();
  if (selectedName == null || selectedName.trim().isEmpty) return {};
  final gps = await LocationService.getCurrentPositionIfPermitted();
  if (gps == null) return {'workAreaGpsStatus': 'unavailable'};
  try {
    final geo = await TehranGeoService.load();
    final match = geo.findAt(gps.latitude, gps.longitude);
    final inside = geo.isInsideNamedArea(selectedName, gps.latitude, gps.longitude);
    return {
      'workAreaGpsStatus': inside ? 'inside' : 'outside',
      'workAreaMatch': inside,
      if (match != null) 'workAreaDetectedNeighborhood': match.neighborhood.name,
      if (match?.districtNumber != null) 'workAreaDetectedDistrict': match!.districtNumber,
      'workAreaBoundaryAmbiguous': match?.ambiguous ?? false,
    };
  } catch (_) {
    return {'workAreaGpsStatus': 'boundary_unavailable'};
  }
}

/// Resolves every stop in the given order and requests each real Neshan leg.""",
"selected work-area GPS evaluation helper")

# Show a clear warning when the rider's physical position is outside the
# chosen work area; do not silently change the selected work area.
replace_once("lib/overlay/profitability_overlay.dart",
"""  List<NeshanPolygon> _workAreaPolygons = const [];""",
"""  List<NeshanPolygon> _workAreaPolygons = const [];
  bool? _workAreaMatch;
  String? _workAreaDetectedNeighborhood;""",
"overlay GPS-vs-selected-area state")
replace_once("lib/overlay/profitability_overlay.dart",
"""          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _rank = null;""",
"""          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _workAreaMatch = data['workAreaMatch'] as bool?;
          _workAreaDetectedNeighborhood = data['workAreaDetectedNeighborhood'] as String?;
          _rank = null;""",
"receive selected-area GPS check")
replace_once("lib/overlay/profitability_overlay.dart",
"""                    workAreaPolygons: _workAreaPolygons,
                    mapKey: _mapKey,""",
"""                    workAreaPolygons: _workAreaPolygons,
                    workAreaMatch: _workAreaMatch,
                    workAreaDetectedNeighborhood: _workAreaDetectedNeighborhood,
                    mapKey: _mapKey,""",
"pass GPS match to mini-map")
replace_once("lib/overlay/profitability_overlay.dart",
"""  final String? insightBestArea;
  // Always passed from the parent""",
"""  final String? insightBestArea;
  final String? workAreaName;
  final LatLng? workAreaCenter;
  final List<NeshanPolygon> workAreaPolygons;
  final bool? workAreaMatch;
  final String? workAreaDetectedNeighborhood;
  final String mapKey;
  // Always passed from the parent""",
"bubble GPS match fields")
replace_once("lib/overlay/profitability_overlay.dart",
"""    this.insightBestArea,
    required this.onReject,""",
"""    this.insightBestArea,
    this.workAreaName,
    this.workAreaCenter,
    this.workAreaPolygons = const [],
    this.workAreaMatch,
    this.workAreaDetectedNeighborhood,
    this.mapKey = '',
    required this.onReject,""",
"bubble GPS match constructor")
replace_once("lib/overlay/profitability_overlay.dart",
"""          if (hasData) ...[
            const SizedBox(height: 4),""",
"""          if (workAreaMatch == false) ...[
            const SizedBox(height: 3),
            Text(
              workAreaDetectedNeighborhood == null
                  ? 'موقعیت فعلی خارج از محدوده کاری انتخاب‌شده است'
                  : 'GPS در $workAreaDetectedNeighborhood است؛ خارج از محدوده انتخابی',
              style: const TextStyle(color: AppColors.accentOrange, fontSize: 9),
              maxLines: 2, overflow: TextOverflow.ellipsis,
            ),
          ],
          if (hasData) ...[
            const SizedBox(height: 4),""",
"show GPS outside selected work area warning")

print("Added selected-area versus live-GPS comparison and area-based trip analytics.")


replace_once("lib/main.dart",
"""import 'services/miare_offer_text_parser.dart';""",
"""import 'services/miare_offer_text_parser.dart';
import 'services/tehran_geo_service.dart';""",
"import Tehran geofence service in offer pipeline")
replace_once("lib/services/tehran_geo_service.dart",
"""      return candidate == name || candidate.startsWith(name) || name.startsWith(candidate);""",
"""      final suffix = candidate.startsWith(name) ? candidate.substring(name.length) : '';
      final directional = ['شمالی', 'جنوبی', 'شرقی', 'غربی', 'مرکزی'];
      if (candidate == name || directional.any((v) => suffix.startsWith(v)) || suffix.startsWith('-')) return true;
      if (name == 'دریاچهچیتگر' && candidate.contains('چیتگر')) return true;
      return candidate.contains(name) &&
          (candidate.startsWith('شهرک') || candidate.startsWith('اراضی'));""",
"match Miare area labels to component neighborhoods")
replace_once("lib/main.dart",
"""    final match = geo.findAt(gps.latitude, gps.longitude);
    final inside = geo.isInsideNamedArea(selectedName, gps.latitude, gps.longitude);""",
"""    final selectedAreas = geo.findByName(selectedName);
    if (selectedAreas.isEmpty) return {'workAreaGpsStatus': 'boundary_unavailable'};
    final match = geo.findAt(gps.latitude, gps.longitude);
    final inside = selectedAreas.any((area) => area.contains(gps.latitude, gps.longitude));""",
"avoid false outside-area warnings when polygon is unavailable")

print("Added geofence import and safe handling for areas without a matched polygon.")


# Miare's documented "قبول مسیر دیگر از مجموعه فعلی" is a distinct offer
# after the first trip was accepted. Never classify it as a new standalone trip.
replace_once("lib/services/miare_offer_text_parser.dart",
"""  static String? detectStatus(Iterable<String> blocks) {""",
"""  static bool isAdditionalRouteOffer(Iterable<String> blocks) {
    final text = normalizeDigits(blocks.join(' ')).replaceAll(RegExp(r'\s+'), ' ');
    return text.contains('قبول مسیر دیگر از مجموعه فعلی') ||
        (text.contains('اضافه می‌کنم') && text.contains('رد پیشنهاد'));
  }

  static String? detectStatus(Iterable<String> blocks) {""",
"detect Miare additional-route proposal")
replace_once("lib/main.dart",
"""    if (appPackage == 'ir.miare.courier') {
      final status = MiareOfferTextParser.detectStatus(blocks.map((b) => b.text));""",
"""    if (appPackage == 'ir.miare.courier') {
      final screenTexts = blocks.map((b) => b.text).toList(growable: false);
      if (MiareOfferTextParser.isAdditionalRouteOffer(screenTexts)) {
        final extracted = learning.isLearned(appPackage)
            ? learning.autoExtract(
                appPackage: appPackage,
                blocks: blocks,
                screenWidth: (args['screenWidth'] as num).toDouble(),
                screenHeight: (args['screenHeight'] as num).toDouble(),
              )
            : <String, String?>{'destination': null, 'fare': null};
        await FlutterOverlayWindow.shareData({
          'type': 'additionalRouteDetected',
          'destination': extracted['destination'],
          'fare': extracted['fare'],
        });
        return;
      } else {
        FlutterOverlayWindow.shareData({'type': 'additionalRouteDismissed'});
      }
      final status = MiareOfferTextParser.detectStatus(screenTexts);""",
"separate additional route from normal offer flow")
replace_once("test/miare_intelligence_test.dart",
"""    test('detects an accepted Miare trip screen', () {""",
"""    test('detects Miare additional route proposal', () {
      expect(MiareOfferTextParser.isAdditionalRouteOffer([
        'قبول مسیر دیگر از مجموعه فعلی', 'اضافه می‌کنم', 'رد پیشنهاد',
      ]), isTrue);
    });
    test('does not classify a normal offer as an additional route', () {
      expect(MiareOfferTextParser.isAdditionalRouteOffer(['انجام میدم', 'مهلت پذیرش ۰۰:۲۵']), isFalse);
    });
    test('detects an accepted Miare trip screen', () {""",
"test additional route detection")

replace_once("lib/overlay/profitability_overlay.dart",
"""  bool _offerAccepted = false;""",
"""  bool _offerAccepted = false;
  String? _additionalRouteDestination;
  double? _additionalRouteFare;""",
"additional route bubble state")
replace_once("lib/overlay/profitability_overlay.dart",
"""      case 'offerAccepted':""",
"""      case 'additionalRouteDetected':
        setState(() {
          _additionalRouteDestination = data!['destination'] as String?;
          _additionalRouteFare = _parseNumber(data['fare']?.toString());
        });
        break;
      case 'additionalRouteDismissed':
        setState(() { _additionalRouteDestination = null; _additionalRouteFare = null; });
        break;
      case 'offerAccepted':""",
"receive additional route offer")
replace_once("lib/overlay/profitability_overlay.dart",
"""                    offerAccepted: _offerAccepted,
                    rank: _rank,""",
"""                    offerAccepted: _offerAccepted,
                    additionalRouteDestination: _additionalRouteDestination,
                    additionalRouteFare: _additionalRouteFare,
                    rank: _rank,""",
"pass additional route data")
replace_once("lib/overlay/profitability_overlay.dart",
"""  final bool offerAccepted;
  final TripRank? rank;""",
"""  final bool offerAccepted;
  final String? additionalRouteDestination;
  final double? additionalRouteFare;
  final TripRank? rank;""",
"bubble additional route fields")
replace_once("lib/overlay/profitability_overlay.dart",
"""    this.offerAccepted = false,
    required this.rank,""",
"""    this.offerAccepted = false,
    this.additionalRouteDestination,
    this.additionalRouteFare,
    required this.rank,""",
"bubble additional route constructor")
replace_once("lib/overlay/profitability_overlay.dart",
"""          if (hasData) ...[
            const SizedBox(height: 4),""",
"""          if (additionalRouteDestination != null || additionalRouteFare != null) ...[
            const SizedBox(height: 5),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: AppColors.accentOrange.withOpacity(0.12),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: AppColors.accentOrange.withOpacity(0.65)),
              ),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text('پیشنهاد مسیر اضافه از میاره',
                  style: TextStyle(color: AppColors.accentOrange, fontSize: 10, fontWeight: FontWeight.bold)),
                if (additionalRouteDestination != null)
                  Text(additionalRouteDestination!,
                    style: const TextStyle(color: Colors.white70, fontSize: 10),
                    maxLines: 2, overflow: TextOverflow.ellipsis),
                if (additionalRouteFare != null)
                  Text('کرایه مسیر اضافه: ' + additionalRouteFare!.toInt().toString() + ' تومان',
                    style: const TextStyle(color: Colors.white70, fontSize: 10)),
                const Text('تصمیم نهایی را در اپ میاره ثبت کن.',
                  style: TextStyle(color: Colors.white54, fontSize: 9)),
              ]),
            ),
          ],
          if (hasData) ...[
            const SizedBox(height: 4),""",
"show distinct additional-route proposal panel")

print("Added explicit detection and separate display for Miare's extra-route proposal.")


# Expose the motorcycle cost profile so "net" estimates never silently assume
# fuel, maintenance and depreciation are free.
replace_once("lib/services/app_settings_service.dart",
"""  static String get vehicleName => _box.get('vehicleName', defaultValue: '') as String;""",
"""  static bool get hasVehicleCostProfile =>
      _box.get('vehicleCostProfileConfigured', defaultValue: false) as bool;
  static String get vehicleName => _box.get('vehicleName', defaultValue: '') as String;""",
"vehicle cost profile configured flag")
replace_once("lib/services/app_settings_service.dart",
"""    await _box.put('depreciationCostPerKm', depreciationCostPerKm);
  }""",
"""    await _box.put('depreciationCostPerKm', depreciationCostPerKm);
    await _box.put('vehicleCostProfileConfigured', true);
  }""",
"mark vehicle cost profile configured")

# Calculate net earnings only when the rider has explicitly configured costs.
replace_once("lib/services/trip_offer_calculator.dart",
"""  final bool? recommended;

  const TripOfferAssessment({""",
"""  final bool? recommended;
  final double netFare;
  final bool netEstimateAvailable;

  const TripOfferAssessment({""",
"assessment net fare fields")
replace_once("lib/services/trip_offer_calculator.dart",
"""    required this.recommended,
  });""",
"""    required this.recommended,
    required this.netFare,
    required this.netEstimateAvailable,
  });""",
"assessment net fare constructor")
replace_once("lib/services/trip_offer_calculator.dart",
"""    final hourly = RankingService.hourlyEarningsFromTotalTime(
      fare: netFare,
      totalTimeMin: totalMinutes,
    );""",
"""    final netAvailable = AppSettingsService.hasVehicleCostProfile;
    final hourly = RankingService.hourlyEarningsFromTotalTime(
      fare: netAvailable ? netFare : fare,
      totalTimeMin: totalMinutes,
    );""",
"do not call gross earnings net")
replace_once("lib/services/trip_offer_calculator.dart",
"""      recommended: hourlyGoal > 0 ? hourly >= hourlyGoal : null,
    );""",
"""      recommended: hourlyGoal > 0 ? hourly >= hourlyGoal : null,
      netFare: netAvailable ? netFare : fare,
      netEstimateAvailable: netAvailable,
    );""",
"return net estimate availability")

# Daily net income subtracts per-trip operating cost only when configured.
replace_once("lib/services/memory_service.dart",
"""import 'ranking_service.dart';""",
"""import 'ranking_service.dart';
import 'app_settings_service.dart';""",
"daily operating cost import")
replace_once("lib/services/memory_service.dart",
"""    final totalEarnings = _sumFare(trips);
    final summary = DailySummary(""",
"""    final totalEarnings = _sumFare(trips);
    final vehicleOperatingCost = trips.fold<double>(
      0.0,
      (sum, trip) => sum + AppSettingsService.operatingCostForDistanceKm(trip.totalDistanceKm),
    );
    final totalDeductions = deductions + vehicleOperatingCost;
    final summary = DailySummary(""",
"calculate daily motorcycle costs")
replace_once("lib/services/memory_service.dart",
"""      deductions: deductions,
      netIncome: totalEarnings + totalReward - deductions,""",
"""      deductions: totalDeductions,
      netIncome: totalEarnings + totalReward - totalDeductions,""",
"subtract vehicle costs from daily net")

# Make the missing cost-profile state explicit on the end-of-day summary.
replace_once("lib/screens/end_of_day_screen.dart",
"""                  _Row(label: strings.netAfterDeductions, value: '${s.netIncome.toInt()} ${strings.toman}'),""",
"""                  _Row(label: strings.netAfterDeductions, value: s.netIncome.toInt().toString() + ' ' + strings.toman),
                  if (!AppSettingsService.hasVehicleCostProfile)
                    const Padding(
                      padding: EdgeInsets.only(top: 6),
                      child: Text(
                        'هزینه سوخت، نگهداری و استهلاک موتور تنظیم نشده؛ مبلغ خالص فعلاً این هزینه‌ها را شامل نمی‌شود.',
                        style: TextStyle(color: AppColors.accentOrange, fontSize: 11),
                      ),
                    ),""",
"warn when daily net excludes vehicle costs")

# Add a dedicated, local-only motorcycle cost form to Settings.
replace_once("lib/screens/settings_screen.dart",
"""          const SizedBox(height: AppSpacing.lg),
          _SectionTitle(t.about),""",
"""          const SizedBox(height: AppSpacing.lg),
          const _SectionTitle('هزینه‌های موتور و محاسبه سود خالص'),
          const _VehicleCostSettings(),
          const SizedBox(height: AppSpacing.lg),
          _SectionTitle(t.about),""",
"add motorcycle cost settings section")

(root / "lib/screens/settings_screen.dart").write_text(
    (root / "lib/screens/settings_screen.dart").read_text(encoding="utf-8") +
r'''

class _VehicleCostSettings extends StatefulWidget {
  const _VehicleCostSettings();
  @override
  State<_VehicleCostSettings> createState() => _VehicleCostSettingsState();
}

class _VehicleCostSettingsState extends State<_VehicleCostSettings> {
  late final TextEditingController _name;
  late final TextEditingController _consumption;
  late final TextEditingController _fuelPrice;
  late final TextEditingController _maintenance;
  late final TextEditingController _depreciation;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    _name = TextEditingController(text: AppSettingsService.vehicleName);
    _consumption = TextEditingController(text: AppSettingsService.fuelConsumptionLPer100Km.toString());
    _fuelPrice = TextEditingController(text: AppSettingsService.fuelPricePerLiter.toString());
    _maintenance = TextEditingController(text: AppSettingsService.maintenanceCostPerKm.toString());
    _depreciation = TextEditingController(text: AppSettingsService.depreciationCostPerKm.toString());
  }

  @override
  void dispose() {
    _name.dispose(); _consumption.dispose(); _fuelPrice.dispose();
    _maintenance.dispose(); _depreciation.dispose();
    super.dispose();
  }

  Widget _field(String label, TextEditingController controller, {String? suffix}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: TextField(
        controller: controller,
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        decoration: InputDecoration(
          labelText: label,
          suffixText: suffix,
          border: const OutlineInputBorder(),
          isDense: true,
        ),
      ),
    );
  }

  Future<void> _save() async {
    final consumption = double.tryParse(_consumption.text.trim().replaceAll(',', '.'));
    final fuelPrice = double.tryParse(_fuelPrice.text.trim().replaceAll(',', '.'));
    final maintenance = double.tryParse(_maintenance.text.trim().replaceAll(',', '.'));
    final depreciation = double.tryParse(_depreciation.text.trim().replaceAll(',', '.'));
    if (consumption == null || fuelPrice == null || maintenance == null || depreciation == null ||
        !consumption.isFinite || !fuelPrice.isFinite || !maintenance.isFinite || !depreciation.isFinite ||
        consumption <= 0 || consumption > 30 || fuelPrice < 0 || maintenance < 0 || depreciation < 0) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('مقادیر هزینه را بررسی کن؛ مصرف سوخت باید بین ۰ تا ۳۰ و بقیه مقادیر نامنفی باشند.')),
      );
      return;
    }
    setState(() => _saving = true);
    await AppSettingsService.setVehicleCostProfile(
      vehicleName: _name.text.trim(),
      fuelConsumptionLPer100Km: consumption,
      fuelPricePerLiter: fuelPrice,
      maintenanceCostPerKm: maintenance,
      depreciationCostPerKm: depreciation,
    );
    if (!mounted) return;
    setState(() => _saving = false);
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('پروفایل هزینه موتور ذخیره شد؛ محاسبه سود خالص فعال شد.')),
    );
  }

  @override
  Widget build(BuildContext context) {
    return _SettingsCard(children: [
      _field('نام یا مدل موتور (اختیاری)', _name),
      _field('مصرف سوخت در ۱۰۰ کیلومتر', _consumption, suffix: 'لیتر'),
      _field('قیمت هر لیتر سوخت', _fuelPrice, suffix: 'تومان'),
      _field('هزینه تعمیر و نگهداری هر کیلومتر', _maintenance, suffix: 'تومان'),
      _field('استهلاک هر کیلومتر', _depreciation, suffix: 'تومان'),
      const Padding(
        padding: EdgeInsets.symmetric(vertical: 6),
        child: Text(
          'این ارقام فقط روی همین گوشی ذخیره می‌شوند. قیمت سوخت و هزینه‌های موتور را مطابق شرایط واقعی خودت وارد کن.',
          style: TextStyle(fontSize: 11, color: Colors.white54),
        ),
      ),
      SizedBox(
        width: double.infinity,
        child: ElevatedButton(
          onPressed: _saving ? null : _save,
          child: Text(_saving ? 'در حال ذخیره...' : 'ذخیره هزینه‌های موتور'),
        ),
      ),
    ]);
  }
}
''',
    encoding="utf-8",
)

print("Added explicit motorcycle cost settings and daily net-income deductions.")


# Surface whether the live profitability score is gross or net.
replace_once("lib/main.dart",
"""      'distanceKm': trip.totalDistanceKm.toStringAsFixed(1),
    });""",
"""      'distanceKm': trip.totalDistanceKm.toStringAsFixed(1),
      'netCostConfigured': AppSettingsService.hasVehicleCostProfile,
    });""",
"send net-cost configuration with ranked trip")
replace_once("lib/main.dart",
"""    'destinations': stops, 'fare': fare, 'acceptanceSeconds': acceptanceSeconds,""",
"""    'destinations': stops, 'fare': fare,
    'netCostConfigured': AppSettingsService.hasVehicleCostProfile,
    'acceptanceSeconds': acceptanceSeconds,""",
"send net-cost configuration with offer")
replace_once("lib/main.dart",
"""    'destinations': orderedDestinationTexts, 'fare': fare,
    'acceptanceSeconds': acceptanceSeconds, ...routeInfo,""",
"""    'destinations': orderedDestinationTexts, 'fare': fare,
    'netCostConfigured': AppSettingsService.hasVehicleCostProfile,
    'acceptanceSeconds': acceptanceSeconds, ...routeInfo,""",
"send net-cost configuration with route result")

replace_once("lib/overlay/profitability_overlay.dart",
"""  bool _offerAccepted = false;""",
"""  bool _offerAccepted = false;
  bool _netCostConfigured = false;""",
"overlay net-cost state")
replace_once("lib/overlay/profitability_overlay.dart",
"""          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _workAreaMatch = data['workAreaMatch'] as bool?;""",
"""          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _netCostConfigured = data['netCostConfigured'] == true;
          _workAreaMatch = data['workAreaMatch'] as bool?;""",
"receive net-cost configuration")
replace_once("lib/overlay/profitability_overlay.dart",
"""          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _rank = TripRank.values.firstWhere(""",
"""          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _netCostConfigured = data['netCostConfigured'] == true;
          _rank = TripRank.values.firstWhere(""",
"receive net-cost configuration on rank")
replace_once("lib/overlay/profitability_overlay.dart",
"""                    offerAccepted: _offerAccepted,
                    additionalRouteDestination:""",
"""                    offerAccepted: _offerAccepted,
                    netCostConfigured: _netCostConfigured,
                    additionalRouteDestination:""",
"pass net-cost state to bubble")
replace_once("lib/overlay/profitability_overlay.dart",
"""  final bool offerAccepted;
  final String? additionalRouteDestination;""",
"""  final bool offerAccepted;
  final bool netCostConfigured;
  final String? additionalRouteDestination;""",
"bubble net-cost field")
replace_once("lib/overlay/profitability_overlay.dart",
"""    this.offerAccepted = false,
    this.additionalRouteDestination,""",
"""    this.offerAccepted = false,
    this.netCostConfigured = false,
    this.additionalRouteDestination,""",
"bubble net-cost constructor")
replace_once("lib/overlay/profitability_overlay.dart",
"""    final isGood = ratio >= 1.0;""",
"""    final isGood = rank != null ? rank != TripRank.bronze : ratio >= 1.0;""",
"color recommendation from net rank when available")
replace_once("lib/overlay/profitability_overlay.dart",
"""            Text('${t.overlayFareLabel} ${fare!.toInt()} ${t.toman}',
                style: const TextStyle(color: Colors.white70, fontSize: 11)),""",
"""            Text(t.overlayFareLabel + ' ' + fare!.toInt().toString() + ' ' + t.toman,
                style: const TextStyle(color: Colors.white70, fontSize: 11)),
            Text(
              netCostConfigured ? 'ارزیابی بر اساس سود پس از هزینه موتور' : 'ارزیابی ناخالص؛ هزینه موتور تنظیم نشده',
              style: TextStyle(
                color: netCostConfigured ? AppColors.primaryTeal : AppColors.accentOrange,
                fontSize: 9,
              ),
            ),""",
"label gross versus net offer evaluation")

print("Added explicit gross/net labeling and motorcycle-cost-aware daily totals.")

replace_once("lib/services/app_settings_service.dart",
"""    if (km <= 0 || !Hive.isBoxOpen(HiveBoxes.appSettings)) return 0.0;""",
"""    if (km <= 0 || !Hive.isBoxOpen(HiveBoxes.appSettings) || !hasVehicleCostProfile) return 0.0;""",
"do not subtract unconfigured vehicle costs")


# Capture only capacity/guarantee values that the official Miare app exposes
# as text. Pink/gray map colors are not inferred from text-only accessibility.
replace_once("lib/services/miare_offer_text_parser.dart",
"""  static bool isAdditionalRouteOffer(Iterable<String> blocks) {""",
"""  static Map<String, dynamic>? parseAreaCapacity(Iterable<String> blocks) {
    final raw = blocks.join(' ');
    final text = normalizeDigits(raw).replaceAll('٬', '').replaceAll(',', '').replaceAll(RegExp(r'\s+'), ' ');
    const areas = [
      'اندرزگو', 'سعادت آباد', 'فاطمی', 'نیاوران', 'ونک', 'دریاچه چیتگر',
      'پونک', 'شهران', 'فردوس', 'صادقیه', 'عباس آباد', 'استاد معین',
      'تهرانسر', 'یافت آباد', 'نازی آباد', '۱۷ شهریور', 'شهر ری',
      'قزوین', 'پیروزی', 'ارتش', 'تهرانپارس', 'پاسداران',
    ];
    String? area;
    for (final candidate in areas) {
      if (normalizeDigits(text).replaceAll(' ', '').contains(normalizeDigits(candidate).replaceAll(' ', ''))) {
        area = candidate;
        break;
      }
    }
    if (area == null) return null;

    String? status;
    if (text.contains('ظرفیت آزاد ندارد') || text.contains('ظرفیت تکمیل') || text.contains('ظرفیت پر')) {
      status = 'full';
    } else if (text.contains('ظرفیت آزاد') || text.contains('ظرفیت خالی') || text.contains('قابل رزرو')) {
      status = 'available';
    }
    int? amountAfter(String label) {
      final match = RegExp(label + r'[^0-9]{0,24}([0-9][0-9,]*)').firstMatch(text);
      if (match == null) return null;
      return int.tryParse(match.group(1)!.replaceAll(',', ''));
    }
    final guarantee = amountAfter('تضمین حداقل درآمد');
    final bonus = amountAfter('درآمد اضافی');
    final minimumFare = amountAfter('کمترین هزینه یک سفر');
    final hours = RegExp(r'([0-2]?[0-9]:[0-5][0-9])\s*(?:تا|الی|-)\s*([0-2]?[0-9]:[0-5][0-9])')
        .allMatches(text).map((m) => m.group(1)! + '-' + m.group(2)!).toList(growable: false);
    if (status == null && guarantee == null && bonus == null && minimumFare == null && hours.isEmpty) return null;
    return {
      'area': area,
      if (status != null) 'capacityStatus': status,
      if (guarantee != null) 'guaranteeIncome': guarantee,
      if (bonus != null) 'extraIncome': bonus,
      if (minimumFare != null) 'minimumFare': minimumFare,
      if (hours.isNotEmpty) 'freeShiftHours': hours,
    };
  }

  static bool isAdditionalRouteOffer(Iterable<String> blocks) {""",
"parse Miare area capacity and guarantees")
replace_once("lib/services/app_settings_service.dart",
"""  static List<Map<String, dynamic>> miareOfferHistory() {""",
"""  static Future<void> recordMiareAreaSnapshot(Map<String, dynamic> snapshot) async {
    final raw = _box.get('miareAreaCapacitySnapshots');
    final items = raw is List
        ? raw.whereType<Map>().map((v) => Map<String, dynamic>.from(v)).toList()
        : <Map<String, dynamic>>[];
    items.add({...snapshot, 'observedAt': DateTime.now().toIso8601String()});
    if (items.length > 200) items.removeRange(0, items.length - 200);
    await _box.put('miareAreaCapacitySnapshots', items);
  }

  static Map<String, dynamic>? latestMiareAreaSnapshot(String area) {
    final raw = _box.get('miareAreaCapacitySnapshots');
    if (raw is! List) return null;
    for (final item in raw.reversed) {
      if (item is Map && item['area'] == area) return Map<String, dynamic>.from(item);
    }
    return null;
  }

  static List<Map<String, dynamic>> miareOfferHistory() {""",
"persist locally observed Miare capacity data")
replace_once("lib/main.dart",
"""      final screenTexts = blocks.map((b) => b.text).toList(growable: false);
      if (MiareOfferTextParser.isAdditionalRouteOffer(screenTexts)) {""",
"""      final screenTexts = blocks.map((b) => b.text).toList(growable: false);
      final capacitySnapshot = MiareOfferTextParser.parseAreaCapacity(screenTexts);
      if (capacitySnapshot != null) {
        await AppSettingsService.recordMiareAreaSnapshot(capacitySnapshot);
        await FlutterOverlayWindow.shareData({'type': 'miareAreaCapacity', ...capacitySnapshot});
        return;
      }
      if (MiareOfferTextParser.isAdditionalRouteOffer(screenTexts)) {""",
"capture observed Miare area capacity from app text")
replace_once("lib/screens/daily_questions_screen.dart",
"""    await FlutterOverlayWindow.shareData({
      'type': 'dailyWorkArea',
      'name': _areaController.text.trim(),
      'lat': workArea.latitude,
      'lng': workArea.longitude,
    });""",
"""    await FlutterOverlayWindow.shareData({
      'type': 'dailyWorkArea',
      'name': _areaController.text.trim(),
      'lat': workArea.latitude,
      'lng': workArea.longitude,
    });
    final capacitySnapshot = AppSettingsService.latestMiareAreaSnapshot(_areaController.text.trim());
    if (capacitySnapshot != null) {
      await FlutterOverlayWindow.shareData({'type': 'miareAreaCapacity', ...capacitySnapshot});
    }""",
"load last observed Miare capacity for selected area")
replace_once("test/miare_intelligence_test.dart",
"""    test('detects Miare additional route proposal', () {""",
"""    test('parses explicit Miare capacity status and guarantee', () {
      final snapshot = MiareOfferTextParser.parseAreaCapacity([
        'منطقه پیروزی', 'ظرفیت آزاد', 'تضمین حداقل درآمد ۲۳۰٬۰۰۰ تومان',
        'درآمد اضافی ۵۰٬۰۰۰ تومان', 'کمترین هزینه یک سفر ۴۰٬۰۰۰ تومان',
      ]);
      expect(snapshot?['area'], 'پیروزی');
      expect(snapshot?['capacityStatus'], 'available');
      expect(snapshot?['guaranteeIncome'], 230000);
      expect(snapshot?['extraIncome'], 50000);
      expect(snapshot?['minimumFare'], 40000);
    });
    test('does not infer capacity from an area name alone', () {
      expect(MiareOfferTextParser.parseAreaCapacity(['منطقه پیروزی']), isNull);
    });
    test('detects Miare additional route proposal', () {""",
"test Miare area capacity parser")

replace_once("lib/overlay/profitability_overlay.dart",
"""  String? _workAreaDetectedNeighborhood;""",
"""  String? _workAreaDetectedNeighborhood;
  String? _capacityStatus;
  int? _areaGuaranteeIncome, _areaExtraIncome, _areaMinimumFare;
  List<String> _freeShiftHours = const [];""",
"overlay Miare capacity state")
replace_once("lib/overlay/profitability_overlay.dart",
"""      case 'additionalRouteDetected':""",
"""      case 'miareAreaCapacity':
        setState(() {
          _capacityStatus = data!['capacityStatus'] as String?;
          _areaGuaranteeIncome = (data['guaranteeIncome'] as num?)?.toInt();
          _areaExtraIncome = (data['extraIncome'] as num?)?.toInt();
          _areaMinimumFare = (data['minimumFare'] as num?)?.toInt();
          _freeShiftHours = (data['freeShiftHours'] as List?)?.whereType<String>().toList() ?? const [];
        });
        break;
      case 'additionalRouteDetected':""",
"receive Miare area capacity snapshot")
replace_once("lib/overlay/profitability_overlay.dart",
"""                    workAreaDetectedNeighborhood: _workAreaDetectedNeighborhood,
                    mapKey: _mapKey,""",
"""                    workAreaDetectedNeighborhood: _workAreaDetectedNeighborhood,
                    capacityStatus: _capacityStatus,
                    areaGuaranteeIncome: _areaGuaranteeIncome,
                    areaExtraIncome: _areaExtraIncome,
                    areaMinimumFare: _areaMinimumFare,
                    freeShiftHours: _freeShiftHours,
                    mapKey: _mapKey,""",
"pass capacity snapshot to bubble")
replace_once("lib/overlay/profitability_overlay.dart",
"""  final String? workAreaDetectedNeighborhood;
  final String mapKey;""",
"""  final String? workAreaDetectedNeighborhood;
  final String? capacityStatus;
  final int? areaGuaranteeIncome, areaExtraIncome, areaMinimumFare;
  final List<String> freeShiftHours;
  final String mapKey;""",
"bubble capacity fields")
replace_once("lib/overlay/profitability_overlay.dart",
"""    this.workAreaDetectedNeighborhood,
    this.mapKey = '',""",
"""    this.workAreaDetectedNeighborhood,
    this.capacityStatus,
    this.areaGuaranteeIncome,
    this.areaExtraIncome,
    this.areaMinimumFare,
    this.freeShiftHours = const [],
    this.mapKey = '',""",
"bubble capacity constructor")
replace_once("lib/overlay/profitability_overlay.dart",
"""          if (workAreaMatch == false) ...[""",
"""          if (capacityStatus != null || areaGuaranteeIncome != null || freeShiftHours.isNotEmpty) ...[
            const SizedBox(height: 3),
            Text(
              'ظرفیت منطقه: ' + (capacityStatus == 'available' ? 'آزاد' : capacityStatus == 'full' ? 'تکمیل' : 'نامشخص'),
              style: TextStyle(
                color: capacityStatus == 'available' ? AppColors.primaryTeal : AppColors.accentOrange,
                fontSize: 9, fontWeight: FontWeight.w600,
              ),
            ),
            if (freeShiftHours.isNotEmpty)
              Text('ساعت‌های آزاد: ' + freeShiftHours.join('، '),
                style: const TextStyle(color: Colors.white54, fontSize: 9)),
            if (areaGuaranteeIncome != null)
              Text('تضمین: ' + areaGuaranteeIncome!.toString() + ' تومان',
                style: const TextStyle(color: Colors.white54, fontSize: 9)),
            if (areaExtraIncome != null)
              Text('درآمد اضافی: ' + areaExtraIncome!.toString() + ' تومان',
                style: const TextStyle(color: Colors.white54, fontSize: 9)),
            if (areaMinimumFare != null)
              Text('حداقل کرایه: ' + areaMinimumFare!.toString() + ' تومان',
                style: const TextStyle(color: Colors.white54, fontSize: 9)),
          ],
          if (workAreaMatch == false) ...[""",
"show only explicitly observed Miare capacity information")

print("Added a text-only Miare capacity snapshot; color-only states remain unknown rather than guessed.")

replace_once("lib/overlay/profitability_overlay.dart",
"""    if (name.isEmpty) return;
    try {
      final geo = await TehranGeoService.load();""",
"""    if (name.isEmpty) return;
    if (mounted) setState(() {
      _capacityStatus = null; _areaGuaranteeIncome = null;
      _areaExtraIncome = null; _areaMinimumFare = null; _freeShiftHours = const [];
      _workAreaMatch = null; _workAreaDetectedNeighborhood = null;
    });
    try {
      final geo = await TehranGeoService.load();""",
"clear stale capacity and GPS data when daily area changes")
replace_once("lib/overlay/profitability_overlay.dart",
"""            Text('منطقه امروز: $workAreaName',
              style: const TextStyle(color: Colors.white70, fontSize: 10),
              maxLines: 1, overflow: TextOverflow.ellipsis),""",
"""            Text('منطقه کاری امروز: ' + workAreaName!,
              style: const TextStyle(color: Colors.white70, fontSize: 10),
              maxLines: 1, overflow: TextOverflow.ellipsis),
            const Text('مرز مرجع محله‌ها؛ مرز رسمی میاره هنوز تأیید نشده',
              style: TextStyle(color: Colors.white38, fontSize: 8)),
            const SizedBox(height: 4),
            SizedBox(
              height: 88,
              child: ClipRRect(
                borderRadius: BorderRadius.circular(9),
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
            ),""",
"label municipal fallback boundaries honestly")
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


# Complete the map data path from the overlay state through ExpandedOrderReview
# into the floating profitability bubble.
replace_once("lib/overlay/profitability_overlay.dart",
"""  final String? insightBestArea;

  const _ExpandedOrderReview({""",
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
  final List<String> freeShiftHours;""",
"expanded review Miare fields")
replace_once("lib/overlay/profitability_overlay.dart",
"""    required this.insightBestHour, required this.insightBestArea,
  });""",
"""    required this.insightBestHour, required this.insightBestArea,
    required this.workAreaName, required this.workAreaCenter,
    required this.workAreaPolygons, required this.mapKey,
    required this.acceptanceSeconds, required this.offerAccepted, required this.netCostConfigured,
    required this.additionalRouteDestination, required this.additionalRouteFare,
    required this.workAreaMatch, required this.workAreaDetectedNeighborhood,
    required this.capacityStatus, required this.areaGuaranteeIncome,
    required this.areaExtraIncome, required this.areaMinimumFare, required this.freeShiftHours,""",
"expanded review Miare constructor")
replace_once("lib/overlay/profitability_overlay.dart",
"""                insightBestArea: insightBestArea, onReject: onReject,""",
"""                insightBestArea: insightBestArea,
                workAreaName: workAreaName,
                workAreaCenter: workAreaCenter,
                workAreaPolygons: workAreaPolygons,
                mapKey: mapKey,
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
"pass all Miare state into profitability bubble")
replace_once("lib/overlay/profitability_overlay.dart",
"""            Text('منطقه امروز: $workAreaName',
              style: const TextStyle(color: Colors.white70, fontSize: 10),
              maxLines: 1, overflow: TextOverflow.ellipsis),""",
"""            Text('منطقه کاری امروز: ' + workAreaName!,
              style: const TextStyle(color: Colors.white70, fontSize: 10),
              maxLines: 1, overflow: TextOverflow.ellipsis),
            const Text('مرز مرجع محله‌ها؛ مرز رسمی میاره هنوز تأیید نشده',
              style: TextStyle(color: Colors.white38, fontSize: 8)),
            const SizedBox(height: 4),
            SizedBox(
              height: 88,
              child: ClipRRect(
                borderRadius: BorderRadius.circular(9),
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
            ),""",
"render work-area polygon in floating widget")
replace_once("lib/services/tehran_geo_service.dart",
"""    return neighborhoods.where((a) => normalizeName(a.name) == name).toList(growable: false);""",
"""    return neighborhoods.where((a) {
      final candidate = normalizeName(a.name);
      if (candidate == name) return true;
      final suffix = candidate.startsWith(name) ? candidate.substring(name.length) : '';
      const directions = ['شمالی', 'جنوبی', 'شرقی', 'غربی', 'مرکزی'];
      if (directions.any((v) => suffix.startsWith(v)) || suffix.startsWith('-')) return true;
      if (name == 'دریاچهچیتگر' && candidate.contains('چیتگر')) return true;
      return candidate.contains(name) &&
          (candidate.startsWith('شهرک') || candidate.startsWith('اراضی'));
    }).toList(growable: false);""",
"avoid false neighborhood matches for Miare area names")
print("Connected the Miare area polygon to the expanded floating widget and tightened name matching.");

replace_once("lib/overlay/profitability_overlay.dart",
"""  final String? insightBestArea;

  const _ExpandedOrderReview({""",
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

  const _ExpandedOrderReview({""",
"expanded review Miare fields")
replace_once("lib/overlay/profitability_overlay.dart",
"""    required this.insightBestHour, required this.insightBestArea,
  });""",
"""    required this.insightBestHour, required this.insightBestArea,
    required this.workAreaName, required this.workAreaCenter,
    required this.workAreaPolygons, required this.mapKey,
    required this.acceptanceSeconds, required this.offerAccepted, required this.netCostConfigured,
    required this.additionalRouteDestination, required this.additionalRouteFare,
    required this.workAreaMatch, required this.workAreaDetectedNeighborhood,
    required this.capacityStatus, required this.areaGuaranteeIncome,
    required this.areaExtraIncome, required this.areaMinimumFare, required this.freeShiftHours,
  });""",
"expanded review Miare constructor")
replace_once("lib/overlay/profitability_overlay.dart",
"""                insightBestArea: insightBestArea, onReject: onReject,""",
"""                insightBestArea: insightBestArea,
                workAreaName: workAreaName,
                workAreaCenter: workAreaCenter,
                workAreaPolygons: workAreaPolygons,
                mapKey: mapKey,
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
"pass all Miare state into profitability bubble")
