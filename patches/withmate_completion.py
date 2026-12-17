from pathlib import Path
import sys
root = Path(sys.argv[1])

def edit(path, old, new, label):
    p = root / path
    s = p.read_text(encoding="utf-8")
    if new in s: return
    if old not in s: raise SystemExit(f"Patch anchor missing: {label} ({path})")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")

edit("lib/services/app_settings_service.dart", "import '../utils/constants.dart';",
     "import '../utils/constants.dart';\nimport 'ranking_service.dart';", "cost model import")

addition = r"""
  // Ordered route and motorcycle settings use additive primitive Hive keys.
  static Future<void> setCurrentTripStops({
    required double originLat, required double originLng,
    required List<Map<String, dynamic>> stops,
  }) async {
    final safe = stops.map((s) => <String, dynamic>{
      'order': (s['order'] as num?)?.toInt() ?? 0,
      'name': s['name']?.toString() ?? '',
      'lat': (s['lat'] as num).toDouble(),
      'lng': (s['lng'] as num).toDouble(),
      'distanceFromOriginKm': (s['distanceFromOriginKm'] as num?)?.toDouble() ?? 0.0,
    }).toList();
    await _box.put('currentTripOriginLat', originLat);
    await _box.put('currentTripOriginLng', originLng);
    await _box.put('currentTripStops', safe);
    await _box.put('currentTripUpdatedAt', DateTime.now().toIso8601String());
  }

  static GeoPoint? currentTripOrigin() {
    final lat = (_box.get('currentTripOriginLat') as num?)?.toDouble();
    final lng = (_box.get('currentTripOriginLng') as num?)?.toDouble();
    if (lat == null || lng == null) return null;
    return GeoPoint(lat, lng);
  }

  static List<Map<String, dynamic>> currentTripStops() {
    final raw = _box.get('currentTripStops');
    if (raw is! List) return const [];
    return raw.whereType<Map>().map((v) => Map<String, dynamic>.from(v)).toList()
      ..sort((a, b) => ((a['order'] as num?)?.toInt() ?? 0)
          .compareTo((b['order'] as num?)?.toInt() ?? 0));
  }

  static Future<void> clearCurrentTripRoute() async {
    await _box.delete('currentTripOriginLat');
    await _box.delete('currentTripOriginLng');
    await _box.delete('currentTripStops');
    await _box.put('currentTripUpdatedAt', DateTime.now().toIso8601String());
  }

  static String get vehicleName => _box.get('vehicleName', defaultValue: '') as String;
  static double get fuelConsumptionLPer100Km =>
      (_box.get('fuelConsumptionLPer100Km', defaultValue: 2.5) as num).toDouble();
  static double get fuelPricePerLiter =>
      (_box.get('fuelPricePerLiter', defaultValue: 0) as num).toDouble();
  static double get maintenanceCostPerKm =>
      (_box.get('maintenanceCostPerKm', defaultValue: 0) as num).toDouble();
  static double get depreciationCostPerKm =>
      (_box.get('depreciationCostPerKm', defaultValue: 0) as num).toDouble();

  static Future<void> setVehicleCostProfile({
    required String vehicleName, required double fuelConsumptionLPer100Km,
    required double fuelPricePerLiter, required double maintenanceCostPerKm,
    required double depreciationCostPerKm,
  }) async {
    await _box.put('vehicleName', vehicleName.trim());
    await _box.put('fuelConsumptionLPer100Km', fuelConsumptionLPer100Km);
    await _box.put('fuelPricePerLiter', fuelPricePerLiter);
    await _box.put('maintenanceCostPerKm', maintenanceCostPerKm);
    await _box.put('depreciationCostPerKm', depreciationCostPerKm);
  }

  static double operatingCostForDistanceKm(double km) {
    // Unit tests and early startup paths may evaluate offers before the
    // settings box is opened. Existing behavior remains zero-cost in that case.
    if (km <= 0 || !Hive.isBoxOpen(HiveBoxes.appSettings)) return 0.0;
    return RankingCostModel.estimate(
      distanceKm: km,
      fuelConsumptionLPer100Km: fuelConsumptionLPer100Km,
      fuelPricePerLiter: fuelPricePerLiter,
      maintenanceCostPerKm: maintenanceCostPerKm,
      depreciationCostPerKm: depreciationCostPerKm,
    );
  }

"""
edit("lib/services/app_settings_service.dart",
     "  // ---- Current trip destination (real, geocoded from an accessibility-",
     addition + "  // ---- Current trip destination (real, geocoded from an accessibility-",
     "route and vehicle settings")

cost = r"""
class RankingCostModel {
  static double estimate({
    required double distanceKm, required double fuelConsumptionLPer100Km,
    required double fuelPricePerLiter, required double maintenanceCostPerKm,
    required double depreciationCostPerKm,
  }) {
    if (distanceKm <= 0) return 0.0;
    final fuel = distanceKm * fuelConsumptionLPer100Km.clamp(0, 100).toDouble() / 100 *
        fuelPricePerLiter.clamp(0, double.infinity).toDouble();
    final maintenance = distanceKm * maintenanceCostPerKm.clamp(0, double.infinity).toDouble();
    final depreciation = distanceKm * depreciationCostPerKm.clamp(0, double.infinity).toDouble();
    return fuel + maintenance + depreciation;
  }
}

"""
edit("lib/services/ranking_service.dart", "class RankingService {", cost + "class RankingService {", "cost model")

edit("lib/services/trip_session_service.dart", "import 'ranking_service.dart';",
     "import 'ranking_service.dart';\nimport 'app_settings_service.dart';", "session cost import")
edit("lib/services/trip_session_service.dart",
"""    final hourlyEarnings = RankingService.estimateHourlyEarnings(
      fare: _fare!,
      timeToOriginMin: _timeToOriginMin!,
      timeToDestinationMin: timeToDestinationMin,
    );
    final rank = RankingService.rank(hourlyEarnings: hourlyEarnings, hourlyGoalValue: hourlyGoalProvider());

    final originToDestMin = (timeToDestinationMin - _timeToOriginMin!).clamp(0, double.infinity);
    final originToDestKm = ((distanceToDestinationKm ?? 0) - (_distanceToOriginKm ?? 0)).clamp(0, double.infinity);
""",
"""    final originToDestMin = (timeToDestinationMin - _timeToOriginMin!).clamp(0, double.infinity);
    final originToDestKm = ((distanceToDestinationKm ?? 0) - (_distanceToOriginKm ?? 0)).clamp(0, double.infinity);
    final totalDistanceKm = (_distanceToOriginKm ?? 0) + originToDestKm;
    final netFare = (_fare! - AppSettingsService.operatingCostForDistanceKm(totalDistanceKm))
        .clamp(0, double.infinity).toDouble();
    final hourlyEarnings = RankingService.estimateHourlyEarnings(
      fare: netFare, timeToOriginMin: _timeToOriginMin!,
      timeToDestinationMin: timeToDestinationMin,
    );
    final rank = RankingService.rank(hourlyEarnings: hourlyEarnings, hourlyGoalValue: hourlyGoalProvider());
""", "net session earnings")
edit("lib/services/trip_session_service.dart",
     "totalDistanceKm: (_distanceToOriginKm ?? 0) + originToDestKm,",
     "totalDistanceKm: totalDistanceKm,", "reuse total distance")

# The preceding CI patch creates this calculator before this script runs.
if root.joinpath("lib/services/trip_offer_calculator.dart").exists():
    edit("lib/services/trip_offer_calculator.dart", "import 'ranking_service.dart';",
         "import 'ranking_service.dart';\nimport 'app_settings_service.dart';", "direct offer cost import")
    edit("lib/services/trip_offer_calculator.dart",
"""    final hourly = RankingService.hourlyEarningsFromTotalTime(
      fare: fare,
      totalTimeMin: totalMinutes,
    );""",
"""    final netFare = (fare - AppSettingsService.operatingCostForDistanceKm(totalDistance))
        .clamp(0, double.infinity).toDouble();
    final hourly = RankingService.hourlyEarningsFromTotalTime(
      fare: netFare,
      totalTimeMin: totalMinutes,
    );""", "net direct-offer earnings")

main_path = root / "lib/main.dart"
main = main_path.read_text(encoding="utf-8")
old = """    await AppSettingsService.setCurrentTripDestination(
      destinationText: orderedDestinationTexts.last, lat: last.latitude, lng: last.longitude);
    return {"""
new = """    await AppSettingsService.setCurrentTripDestination(
      destinationText: orderedDestinationTexts.last, lat: last.latitude, lng: last.longitude);
    await AppSettingsService.setCurrentTripStops(
      originLat: originPoint.latitude, originLng: originPoint.longitude,
      stops: stopDetails);
    return {"""
if new not in main:
    if old not in main: raise SystemExit("Multi-stop persistence anchor missing in lib/main.dart")
    main_path.write_text(main.replace(old, new, 1), encoding="utf-8")

# Clear stale route data when a new offer starts, and retain legacy single-stop routes.
edit("lib/main.dart",
     """  TripSessionService.instance.beginDirectOffer(originText: origin, fareText: fare);""",
     """  try {
    TripSessionService.instance.beginDirectOffer(originText: origin, fareText: fare);
  } catch (error, stackTrace) {
    debugPrint('WithMate beginDirectOffer failed: $error');
    debugPrintStack(stackTrace: stackTrace);
  }
  try {
    await AppSettingsService.clearCurrentTripRoute();
  } catch (error, stackTrace) {
    debugPrint('WithMate previous route cleanup skipped: $error');
    debugPrintStack(stackTrace: stackTrace);
  }""",
     "guard session setup and route cleanup")

map_source = r"""import 'dart:async';
import 'package:flutter/material.dart';
import 'package:hive/hive.dart';
import 'package:neshan_maps_flutter/map.dart';
import 'package:latlong2/latlong.dart';
import '../services/app_settings_service.dart';
import '../services/location_service.dart';
import '../services/neshan_service.dart';
import '../utils/app_strings.dart';
import '../utils/constants.dart';

class MapScreen extends StatefulWidget {
  const MapScreen({super.key});
  @override
  State<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends State<MapScreen> {
  static const _mapKey = String.fromEnvironment('NESHAN_WEB_MAP_KEY');
  final NeshanMapController _controller = NeshanMapController();
  StreamSubscription<BoxEvent>? _tripSub;
  LatLng? _origin;
  List<Map<String, dynamic>> _stops = const [];
  NeshanRoute? _route;
  bool _loading = true, _complete = false;
  String? _message;

  @override
  void initState() {
    super.initState();
    _load();
    _tripSub = AppSettingsService.watchCurrentTrip().listen((_) => _load());
  }

  @override
  void dispose() {
    _tripSub?.cancel();
    _controller.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    if (mounted) setState(() { _loading = true; _message = null; });
    final stored = AppSettingsService.currentTripOrigin();
    final gps = await LocationService.getCurrentPosition();
    final manual = AppSettingsService.manualCityCoords();
    final center = stored ?? (gps != null ? GeoPoint(gps.latitude, gps.longitude) : manual);
    final storedStops = AppSettingsService.currentTripStops();
    final legacyDestination = AppSettingsService.currentTripDestination();
    final stops = storedStops.isNotEmpty ? storedStops :
        (legacyDestination == null ? <Map<String, dynamic>>[] : [
          {'order': 1, 'name': AppSettingsService.currentTripDestinationText() ?? 'مقصد',
           'lat': legacyDestination.latitude, 'lng': legacyDestination.longitude},
        ]);
    if (center == null) {
      if (!mounted) return;
      setState(() {
        _origin = null; _stops = stops; _route = null; _loading = false;
        _complete = false;
        _message = 'برای نمایش مسیر، موقعیت مکانی یا شهر محل فعالیت را مشخص کنید.';
      });
      return;
    }

    final origin = LatLng(center.latitude, center.longitude);
    final points = <List<double>>[];
    var distance = 0.0, duration = 0.0, failed = false;
    var from = origin;
    for (final stop in stops) {
      final lat = (stop['lat'] as num?)?.toDouble();
      final lng = (stop['lng'] as num?)?.toDouble();
      if (lat == null || lng == null) { failed = true; break; }
      final to = LatLng(lat, lng);
      final leg = await NeshanService.getRoute(
        originLat: from.latitude, originLng: from.longitude,
        destLat: to.latitude, destLng: to.longitude,
      );
      if (leg == null || leg.distanceMeters <= 0 || leg.durationSeconds <= 0) {
        failed = true; break;
      }
      distance += leg.distanceMeters;
      duration += leg.durationSeconds;
      for (final p in [...leg.polylinePoints, [to.latitude, to.longitude]]) {
        if (points.isEmpty || points.last[0] != p[0] || points.last[1] != p[1]) points.add(p);
      }
      from = to;
    }
    final route = points.length >= 2 && distance > 0
        ? NeshanRoute(distanceMeters: distance, durationSeconds: duration, polylinePoints: points)
        : null;
    if (!mounted) return;
    setState(() {
      _origin = origin; _stops = stops; _route = route; _loading = false;
      _complete = stops.isNotEmpty && route != null && !failed;
      _message = stops.isEmpty ? 'هنوز مقصد فعالی ثبت نشده است.'
          : failed ? 'بخشی از مسیر در نشان محاسبه نشد؛ ترتیب توقف‌ها حفظ شده است.' : null;
    });
    await _controller.ready;
    _controller.moveToLocation(origin.latitude, origin.longitude, zoom: 14);
    _controller.clearPolylines();
    if (route != null) {
      _controller.addPolyline(NeshanPolyline(
        id: 'withmate-multi-stop-route',
        coordinates: route.polylinePoints.map((p) => LatLng(p[0], p[1])).toList(),
        color: AppColors.primaryTeal, width: 5,
      ));
    }
  }

  @override
  Widget build(BuildContext context) {
    final strings = AppStrings.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(strings.smartMap)),
      body: Stack(children: [
        NeshanMap(
          mapKey: _mapKey, controller: _controller,
          config: NeshanMapConfig(
            initialCenter: _origin ?? const LatLng(35.7219, 51.3347), initialZoom: 13,
          ),
          markers: [
            if (_origin != null) NeshanMarker(id: 'order-origin', position: _origin!,
              title: 'مبدأ سفارش', color: AppColors.accentOrange),
            for (var i = 0; i < _stops.length; i++) NeshanMarker(
              id: 'delivery-stop-@@DART@@{i + 1}',
              position: LatLng((_stops[i]['lat'] as num).toDouble(), (_stops[i]['lng'] as num).toDouble()),
              title: 'توقف @@DART@@{i + 1}', color: AppColors.primaryTeal,
            ),
          ],
        ),
        if (_loading) const Positioned.fill(
          child: Center(child: CircularProgressIndicator(color: AppColors.primaryTeal))),
        Positioned(left: AppSpacing.md, right: AppSpacing.md, bottom: AppSpacing.md,
          child: _RouteInfoCard(route: _route, stops: _stops, message: _message,
            complete: _complete, strings: strings)),
      ]),
    );
  }
}

class _RouteInfoCard extends StatelessWidget {
  final NeshanRoute? route;
  final List<Map<String, dynamic>> stops;
  final String? message;
  final bool complete;
  final AppStrings strings;
  const _RouteInfoCard({required this.route, required this.stops, required this.message,
    required this.complete, required this.strings});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final minutes = route == null ? null : (route!.durationSeconds / 60).round();
    final km = route == null ? null : (route!.distanceMeters / 1000).toStringAsFixed(1);
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(color: theme.colorScheme.surface,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        border: Border.all(color: theme.colorScheme.outline.withOpacity(0.35)),
        boxShadow: const [BoxShadow(color: Colors.black45, blurRadius: 12, offset: Offset(0, 4))]),
      child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
          Text(strings.bestRouteTraffic, style: TextStyle(color: theme.colorScheme.onSurface.withOpacity(0.65), fontSize: 12)),
          if (complete) Text('@@DART@@{stops.length} توقف',
            style: const TextStyle(color: AppColors.primaryTeal, fontWeight: FontWeight.bold)),
        ]),
        if (stops.isNotEmpty) ...[
          const SizedBox(height: AppSpacing.sm),
          ...stops.asMap().entries.map((e) => Padding(
            padding: const EdgeInsets.symmetric(vertical: 2),
            child: Row(children: [
              Container(width: 22, height: 22, alignment: Alignment.center,
                decoration: BoxDecoration(color: AppColors.primaryTeal.withOpacity(0.16), borderRadius: BorderRadius.circular(7)),
                child: Text('@@DART@@{e.key + 1}', style: const TextStyle(color: AppColors.primaryTeal, fontSize: 11, fontWeight: FontWeight.bold))),
              const SizedBox(width: 8),
              Expanded(child: Text("@@DART@@{e.value['name'] ?? 'مقصد'}", maxLines: 1, overflow: TextOverflow.ellipsis,
                style: TextStyle(color: theme.colorScheme.onSurface, fontSize: 12))),
            ]),
          )),
        ],
        if (minutes != null && km != null) ...[
          const SizedBox(height: AppSpacing.sm),
          Text('@@DART@@{minutes} @@DART@@{strings.minutesUnit} · @@DART@@{km} @@DART@@{strings.kmUnit}',
            style: TextStyle(color: theme.colorScheme.onSurface, fontWeight: FontWeight.bold, fontSize: 15)),
        ],
        if (message != null) Padding(padding: const EdgeInsets.only(top: AppSpacing.xs),
          child: Text(message!, style: TextStyle(color: theme.colorScheme.onSurface.withOpacity(0.65), fontSize: 11))),
      ]),
    );
  }
}
"""
map_source = map_source.replace("@@DART@@", "$")
(root / "lib/screens/map_screen.dart").write_text(map_source, encoding="utf-8")

edit("lib/screens/settings_screen.dart",
"""          const SizedBox(height: AppSpacing.lg),
          _SectionTitle(t.account),""",
"""          const SizedBox(height: AppSpacing.lg),
          const _SectionTitle('موتورسیکلت و هزینه‌های عملیاتی'),
          const _VehicleCostSettings(),
          const SizedBox(height: AppSpacing.lg),
          _SectionTitle(t.account),""", "vehicle settings section")

vehicle = r"""
class _VehicleCostSettings extends StatefulWidget {
  const _VehicleCostSettings();
  @override
  State<_VehicleCostSettings> createState() => _VehicleCostSettingsState();
}
class _VehicleCostSettingsState extends State<_VehicleCostSettings> {
  late final _name = TextEditingController(text: AppSettingsService.vehicleName);
  late final _fuel = TextEditingController(text: AppSettingsService.fuelConsumptionLPer100Km.toString());
  late final _price = TextEditingController(text: AppSettingsService.fuelPricePerLiter.toStringAsFixed(0));
  late final _maint = TextEditingController(text: AppSettingsService.maintenanceCostPerKm.toStringAsFixed(0));
  late final _wear = TextEditingController(text: AppSettingsService.depreciationCostPerKm.toStringAsFixed(0));
  bool _saving = false;
  @override
  void dispose() { _name.dispose(); _fuel.dispose(); _price.dispose(); _maint.dispose(); _wear.dispose(); super.dispose(); }
  double _num(TextEditingController c) {
    const fa = '۰۱۲۳۴۵۶۷۸۹', ar = '٠١٢٣٤٥٦٧٨٩';
    var s = c.text.trim().replaceAll(',', '').replaceAll('٬', '');
    for (var i = 0; i < 10; i++) { s = s.replaceAll(fa[i], '$i').replaceAll(ar[i], '$i'); }
    return double.tryParse(s) ?? 0;
  }
  Future<void> _save() async {
    if (_saving) return;
    final f = _num(_fuel), p = _num(_price), m = _num(_maint), w = _num(_wear);
    if (f < 0 || f > 100 || p < 0 || m < 0 || w < 0) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('مقادیر هزینه باید معتبر و غیرمنفی باشند.')));
      return;
    }
    setState(() => _saving = true);
    await AppSettingsService.setVehicleCostProfile(vehicleName: _name.text,
      fuelConsumptionLPer100Km: f, fuelPricePerLiter: p,
      maintenanceCostPerKm: m, depreciationCostPerKm: w);
    if (!mounted) return;
    setState(() => _saving = false);
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('مشخصات وسیله و هزینه‌ها ذخیره شد.')));
  }
  Widget _field(String label, TextEditingController c, String suffix) => Padding(
    padding: const EdgeInsets.only(bottom: AppSpacing.sm),
    child: TextField(controller: c, keyboardType: const TextInputType.numberWithOptions(decimal: true),
      decoration: InputDecoration(labelText: label, suffixText: suffix)));
  @override
  Widget build(BuildContext context) => _SettingsCard(children: [
    Padding(padding: const EdgeInsets.only(top: AppSpacing.sm),
      child: TextField(controller: _name, decoration: const InputDecoration(labelText: 'نوع / مدل موتورسیکلت'))),
    _field('مصرف سوخت در ۱۰۰ کیلومتر', _fuel, 'لیتر'),
    _field('قیمت هر لیتر سوخت', _price, 'تومان'),
    _field('هزینه نگهداری به‌ازای هر کیلومتر', _maint, 'تومان'),
    _field('استهلاک به‌ازای هر کیلومتر', _wear, 'تومان'),
    Padding(padding: const EdgeInsets.only(bottom: AppSpacing.sm),
      child: SizedBox(width: double.infinity, child: ElevatedButton(
        onPressed: _saving ? null : _save, child: Text(_saving ? 'در حال ذخیره…' : 'ذخیره مشخصات و هزینه‌ها')))),
    Padding(padding: const EdgeInsets.only(bottom: AppSpacing.sm),
      child: Text('هزینه سوخت، نگهداری و استهلاک از کرایه ناخالص کسر می‌شود؛ رتبه سفر بر اساس درآمد خالص ساعتی خواهد بود.',
        style: Theme.of(context).textTheme.bodySmall)),
  ]);
}
"""
sp = root / "lib/screens/settings_screen.dart"
ss = sp.read_text(encoding="utf-8")
if "class _VehicleCostSettings extends StatefulWidget" not in ss:
    sp.write_text(ss + "\n" + vehicle, encoding="utf-8")

test = r"""import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/ranking_service.dart';
void main() {
  group('RankingCostModel', () {
    test('calculates fuel, maintenance and depreciation', () {
      expect(RankingCostModel.estimate(distanceKm: 20,
        fuelConsumptionLPer100Km: 2.5, fuelPricePerLiter: 30000,
        maintenanceCostPerKm: 500, depreciationCostPerKm: 700), 39000);
    });
    test('returns zero for invalid negative values or zero distance', () {
      expect(RankingCostModel.estimate(distanceKm: 0, fuelConsumptionLPer100Km: 2.5,
        fuelPricePerLiter: 30000, maintenanceCostPerKm: 500, depreciationCostPerKm: 700), 0);
      expect(RankingCostModel.estimate(distanceKm: 10, fuelConsumptionLPer100Km: -5,
        fuelPricePerLiter: -1, maintenanceCostPerKm: -2, depreciationCostPerKm: -3), 0);
    });
  });
}
"""
(root / "test/ranking_cost_model_test.dart").write_text(test, encoding="utf-8")
print("WithMate full-screen route, vehicle settings and net-income model applied.")
