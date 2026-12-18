from pathlib import Path
import sys

root = Path(sys.argv[1])

def edit(path, old, new, label):
    p = root / path
    source = p.read_text(encoding='utf-8')
    if new in source:
        return
    if old not in source:
        raise SystemExit(f'Work-area patch anchor missing: {label} ({path})')
    p.write_text(source.replace(old, new, 1), encoding='utf-8')

edit('lib/services/app_settings_service.dart',
"""  static String? todayArea() => _box.get('todayArea') as String?;
""",
"""  static String? todayArea() => _box.get('todayArea') as String?;

  // Work-area coordinates are independent from the rider's physical GPS.
  // They are valid only for the current local day.
  static Future<void> setTodayWorkArea({
    required String name,
    required double lat,
    required double lng,
  }) async {
    await _box.put('todayWorkAreaDate', _todayKey());
    await _box.put('todayWorkAreaName', name.trim());
    await _box.put('todayWorkAreaLat', lat);
    await _box.put('todayWorkAreaLng', lng);
  }

  static GeoPoint? todayWorkAreaCoords() {
    if (_box.get('todayWorkAreaDate') != _todayKey()) return null;
    final lat = (_box.get('todayWorkAreaLat') as num?)?.toDouble();
    final lng = (_box.get('todayWorkAreaLng') as num?)?.toDouble();
    if (lat == null || lng == null || lat < -90 || lat > 90 || lng < -180 || lng > 180) return null;
    return GeoPoint(lat, lng);
  }

  static String? todayWorkAreaName() =>
      _box.get('todayWorkAreaDate') == _todayKey()
          ? _box.get('todayWorkAreaName') as String?
          : null;
""", 'daily work-area persistence')

edit('lib/services/app_settings_service.dart',
"""  static Future<void> clearCurrentTripRoute() async {
    await _box.delete('currentTripOriginLat');
    await _box.delete('currentTripOriginLng');
    await _box.delete('currentTripStops');
    await _box.put('currentTripUpdatedAt', DateTime.now().toIso8601String());
  }
""",
"""  static Future<void> clearCurrentTripRoute() async {
    await _box.delete('currentTripOriginLat');
    await _box.delete('currentTripOriginLng');
    await _box.delete('currentTripStops');
    await _box.delete('currentTripDestText');
    await _box.delete('currentTripDestLat');
    await _box.delete('currentTripDestLng');
    await _box.put('currentTripUpdatedAt', DateTime.now().toIso8601String());
  }
""", 'clear legacy destination with daily route reset')

service = r'''import '../utils/constants.dart';
import 'neshan_service.dart';

class WorkAreaSelection {
  final String name;
  final double latitude;
  final double longitude;
  const WorkAreaSelection({required this.name, required this.latitude, required this.longitude});
}

class WorkAreaService {
  /// Resolves the selected work area, not the rider's current GPS point.
  /// The search center is only a geographic bias for Neshan text search.
  static Future<WorkAreaSelection?> resolve({
    required String name,
    required GeoPoint searchCenter,
    String cityContext = '',
  }) async {
    final cleanName = name.trim();
    if (cleanName.isEmpty || NeshanConfig.apiKey.isEmpty) return null;
    final city = cityContext.trim();
    final query = city.isEmpty || cleanName.contains(city) ? cleanName : '$cleanName $city';
    final results = await NeshanService.search(
      query,
      centerLat: searchCenter.latitude,
      centerLng: searchCenter.longitude,
    ).timeout(const Duration(seconds: 10), onTimeout: () => <Map<String, dynamic>>[]);
    for (final item in results) {
      final location = item['location'];
      if (location is! Map) continue;
      final lat = location['y'];
      final lng = location['x'];
      if (lat is! num || lng is! num) continue;
      final latitude = lat.toDouble();
      final longitude = lng.toDouble();
      if (latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) continue;
      final title = item['title']?.toString().trim() ?? '';
      return WorkAreaSelection(
        name: title.isNotEmpty ? title : cleanName,
        latitude: latitude,
        longitude: longitude,
      );
    }
    return null;
  }
}
'''
service_path = root / 'lib/services/work_area_service.dart'
if not service_path.exists():
    service_path.write_text(service, encoding='utf-8')

edit('lib/screens/daily_questions_screen.dart',
"""import 'package:flutter/material.dart';
import 'package:hive/hive.dart';
""",
"""import 'package:flutter/material.dart';
import 'package:hive/hive.dart';
import 'package:neshan_maps_flutter/map.dart';
import 'package:latlong2/latlong.dart';
""", 'daily screen map imports')
edit('lib/screens/daily_questions_screen.dart',
"""import '../services/overlay_service.dart';
""",
"""import '../services/overlay_service.dart';
import '../services/location_service.dart';
import '../services/work_area_service.dart';
import '../models/user_profile.dart';
""", 'daily screen work-area imports')
edit('lib/screens/daily_questions_screen.dart',
"""  final _areaController = TextEditingController();
  String _shiftType = 'single';""",
"""  final _areaController = TextEditingController();
  WorkAreaSelection? _resolvedWorkArea;
  bool _resolvingWorkArea = false;
  String? _workAreaError;
  final NeshanMapController _workAreaMapController = NeshanMapController();
  static const _mapKey = String.fromEnvironment('NESHAN_WEB_MAP_KEY');
  String _shiftType = 'single';""", 'daily screen work-area state')
edit('lib/screens/daily_questions_screen.dart',
"""      _areaController.text.trim().isNotEmpty;
""",
"""      _areaController.text.trim().isNotEmpty &&
      _resolvedWorkArea != null &&
      _resolvedWorkArea!.name.isNotEmpty;
""", 'require resolved area before shift start')
edit('lib/screens/daily_questions_screen.dart',
"""    _areaController.dispose();
    super.dispose();
""",
"""    _areaController.dispose();
    _workAreaMapController.dispose();
    super.dispose();
""", 'dispose mini-map controller')
edit('lib/screens/daily_questions_screen.dart',
"""  Future<void> _submit() async {
""",
"""  Future<void> _resolveWorkArea() async {
    final requested = _areaController.text.trim();
    if (requested.isEmpty || _resolvingWorkArea) return;
    setState(() { _resolvingWorkArea = true; _workAreaError = null; _resolvedWorkArea = null; });
    try {
      final gps = await LocationService.getCurrentPosition();
      String city = '';
      try {
        final profile = Hive.box<UserProfile>(HiveBoxes.userProfile).get('profile');
        city = profile?.city ?? '';
      } catch (_) {}
      final knownCity = findKnownCityByNameFa(city);
      final center = gps != null
          ? GeoPoint(gps.latitude, gps.longitude)
          : (AppSettingsService.manualCityCoords() ?? AppSettingsService.lastKnownLocation() ?? knownCity?.coords);
      if (center == null) {
        throw StateError('برای پیدا کردن منطقه، شهر محل فعالیت را در تنظیمات مشخص کن یا دسترسی موقعیت را فعال کن.');
      }
      final resolved = await WorkAreaService.resolve(
        name: requested, searchCenter: center, cityContext: city,
      );
      if (!mounted) return;
      if (resolved == null) {
        setState(() => _workAreaError = 'این منطقه در نقشه نشان پیدا نشد. نام محله یا خیابان را دقیق‌تر وارد کن.');
      } else {
        setState(() => _resolvedWorkArea = resolved);
      }
    } catch (error) {
      if (mounted) setState(() => _workAreaError = error.toString().replaceFirst('Bad state: ', ''));
    } finally {
      if (mounted) setState(() => _resolvingWorkArea = false);
    }
  }

  Future<void> _submit() async {
""", 'resolve selected work area')
edit('lib/screens/daily_questions_screen.dart',
"""    await AppSettingsService.markDailyQuestionsAnsweredToday(
      areaToday: _areaController.text.trim(),
      energyLevel1to10: _energy1to10,
      shiftType: _shiftType,
    );
""",
"""    await AppSettingsService.markDailyQuestionsAnsweredToday(
      areaToday: _areaController.text.trim(),
      energyLevel1to10: _energy1to10,
      shiftType: _shiftType,
    );
    await AppSettingsService.clearCurrentTripRoute();
    final workArea = _resolvedWorkArea!;
    await AppSettingsService.setTodayWorkArea(
      name: _areaController.text.trim(),
      lat: workArea.latitude,
      lng: workArea.longitude,
    );
""", 'persist selected area coordinates')

old = r'''            _Question(
              number: 5,
              text: strings.areaToday,
              child: TextField(
                controller: _areaController,
                style: TextStyle(color: onSurface),
                decoration: _decoration(context, strings.areaHint),
                onChanged: (_) => setState(() {}),
              ),
            ),'''
new = r'''            _Question(
              number: 5,
              text: strings.areaToday,
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                TextField(
                  controller: _areaController,
                  style: TextStyle(color: onSurface),
                  decoration: _decoration(context, strings.areaHint),
                  onChanged: (_) => setState(() { _resolvedWorkArea = null; _workAreaError = null; }),
                ),
                const SizedBox(height: AppSpacing.sm),
                SizedBox(width: double.infinity, child: OutlinedButton.icon(
                  onPressed: _resolvingWorkArea || _areaController.text.trim().isEmpty ? null : _resolveWorkArea,
                  icon: _resolvingWorkArea
                      ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.map_outlined),
                  label: Text(_resolvingWorkArea ? 'در حال پیدا کردن منطقه...' : 'پیدا کردن منطقه روی نقشه نشان'),
                )),
                if (_workAreaError != null) Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(_workAreaError!, style: const TextStyle(color: AppColors.errorRed, fontSize: 12)),
                ),
                if (_resolvedWorkArea != null) ...[
                  const SizedBox(height: AppSpacing.sm),
                  Container(
                    height: 190,
                    clipBehavior: Clip.antiAlias,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(AppRadius.lg),
                      border: Border.all(color: AppColors.primaryTeal.withOpacity(0.55)),
                    ),
                    child: Stack(children: [
                      NeshanMap(
                        mapKey: _mapKey,
                        controller: _workAreaMapController,
                        config: NeshanMapConfig(
                          initialCenter: LatLng(_resolvedWorkArea!.latitude, _resolvedWorkArea!.longitude),
                          initialZoom: 14,
                        ),
                      ),
                      const IgnorePointer(child: Center(
                        child: Icon(Icons.location_on, color: AppColors.errorRed, size: 38),
                      )),
                      Positioned(left: 8, right: 8, bottom: 8, child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                        decoration: BoxDecoration(color: AppColors.darkNavy.withOpacity(0.88), borderRadius: BorderRadius.circular(8)),
                        child: Text('محدوده انتخابی: ${_areaController.text.trim()}',
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w600)),
                      )),
                    ]),
                  ),
                  const SizedBox(height: 4),
                  Text('نقشه روی مختصات منطقه کاری تنظیم شد؛ موقعیت GPS تو مستقل باقی می‌ماند.',
                    style: TextStyle(color: onSurface.withOpacity(0.62), fontSize: 11)),
                ],
              ]),
            ),'''
edit('lib/screens/daily_questions_screen.dart', old, new, 'area question map preview')

# The generated full-screen multi-stop map focuses the chosen work area
# when no active order route exists; an active route keeps its order origin.
edit('lib/screens/map_screen.dart',
"""  LatLng? _origin;
  List<Map<String, dynamic>> _stops = const [];
""",
"""  LatLng? _origin;
  bool _showingWorkArea = false;
  List<Map<String, dynamic>> _stops = const [];
""", 'map work-area focus state')
old_center = r'''    final stored = AppSettingsService.currentTripOrigin();
    final gps = await LocationService.getCurrentPosition();
    final manual = AppSettingsService.manualCityCoords();
    final center = stored ?? (gps != null ? GeoPoint(gps.latitude, gps.longitude) : manual);
    final storedStops = AppSettingsService.currentTripStops();
    final legacyDestination = AppSettingsService.currentTripDestination();
    final stops = storedStops.isNotEmpty ? storedStops :
        (legacyDestination == null ? <Map<String, dynamic>>[] : [
          {'order': 1, 'name': AppSettingsService.currentTripDestinationText() ?? 'مقصد',
           'lat': legacyDestination.latitude, 'lng': legacyDestination.longitude},
        ]);'''
new_center = r'''    final stored = AppSettingsService.currentTripOrigin();
    final gps = await LocationService.getCurrentPosition();
    final manual = AppSettingsService.manualCityCoords();
    final storedStops = AppSettingsService.currentTripStops();
    final legacyDestination = AppSettingsService.currentTripDestination();
    final stops = storedStops.isNotEmpty ? storedStops :
        (legacyDestination == null ? <Map<String, dynamic>>[] : [
          {'order': 1, 'name': AppSettingsService.currentTripDestinationText() ?? 'مقصد',
           'lat': legacyDestination.latitude, 'lng': legacyDestination.longitude},
        ]);
    final workArea = AppSettingsService.todayWorkAreaCoords();
    final hasActiveRoute = stops.isNotEmpty;
    final workAreaFocus = !hasActiveRoute && workArea != null;
    final center = hasActiveRoute
        ? (stored ?? (gps != null ? GeoPoint(gps.latitude, gps.longitude) : manual))
        : (workArea ?? (gps != null ? GeoPoint(gps.latitude, gps.longitude) : manual));'''
edit('lib/screens/map_screen.dart', old_center, new_center, 'separate active route origin from daily work area')
edit('lib/screens/map_screen.dart',
"""        _origin = null; _stops = stops; _route = null; _loading = false;
        _complete = false;
""",
"""        _origin = null; _showingWorkArea = false; _stops = stops; _route = null; _loading = false;
        _complete = false;
""", 'clear map focus state')
edit('lib/screens/map_screen.dart',
"""      _origin = origin; _stops = stops; _route = route; _loading = false;
      _complete = stops.isNotEmpty && route != null && !failed;
      _message = stops.isEmpty ? 'هنوز مقصد فعالی ثبت نشده است.'
""",
"""      _origin = origin; _showingWorkArea = workAreaFocus; _stops = stops; _route = route; _loading = false;
      _complete = stops.isNotEmpty && route != null && !failed;
      _message = stops.isEmpty
          ? (workAreaFocus ? 'نقشه روی منطقه کاری امروز تنظیم شده است.' : 'هنوز مقصد فعالی ثبت نشده است.')
""", 'show selected area status')
edit('lib/screens/map_screen.dart',
"""            if (_origin != null) NeshanMarker(id: 'order-origin', position: _origin!,
              title: 'مبدأ سفارش', color: AppColors.accentOrange),
""",
"""            if (_origin != null) NeshanMarker(id: _showingWorkArea ? 'today-work-area' : 'order-origin', position: _origin!,
              title: _showingWorkArea ? 'منطقه کاری امروز' : 'مبدأ سفارش', color: AppColors.accentOrange),
""", 'label work-area marker distinctly')

print('Applied daily work-area geocoding, independent coordinate persistence, mini-map preview and map centering.')
