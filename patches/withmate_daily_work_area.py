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

edit('lib/screens/map_screen.dart',
"""  LatLng? _origin;
  LatLng? _destination;
""",
"""  LatLng? _origin;
  LatLng? _mapCenter;
  LatLng? _destination;
""", 'map center state')
old_load = r'''    final position = await LocationService.getCurrentPosition();
    final origin = position != null
        ? LatLng(position.latitude, position.longitude)
        : const LatLng(35.7219, 51.3347); // fallback if GPS/permission unavailable

    // Real destination once the Accessibility Service + Template Learning
    // have actually read and geocoded one (see main.dart's _resolveRoute);
    // otherwise an offset placeholder so the screen still shows *something*
    // before the first real order of the session.
    final realDest = AppSettingsService.currentTripDestination();
    final destination = realDest != null
        ? LatLng(realDest.latitude, realDest.longitude)
        : LatLng(origin.latitude + 0.01, origin.longitude + 0.02);

    final route = await NeshanService.getRoute(
      originLat: origin.latitude,
      originLng: origin.longitude,
      destLat: destination.latitude,
      destLng: destination.longitude,
    );'''
new_load = r'''    final position = await LocationService.getCurrentPosition();
    final gpsPoint = position != null
        ? LatLng(position.latitude, position.longitude)
        : null;
    final workArea = AppSettingsService.todayWorkAreaCoords();
    final workAreaPoint = workArea == null ? null : LatLng(workArea.latitude, workArea.longitude);
    final origin = gpsPoint ?? workAreaPoint ?? const LatLng(35.6892, 51.3890);

    // With no active delivery, focus the map on the area chosen for today's shift.
    // The rider's live GPS remains separate and is never overwritten by this choice.
    final realDest = AppSettingsService.currentTripDestination();
    final destination = realDest == null ? null : LatLng(realDest.latitude, realDest.longitude);
    final route = destination == null || gpsPoint == null ? null : await NeshanService.getRoute(
      originLat: gpsPoint.latitude,
      originLng: gpsPoint.longitude,
      destLat: destination.latitude,
      destLng: destination.longitude,
    );
    final mapCenter = destination == null && workAreaPoint != null ? workAreaPoint : origin;'''
edit('lib/screens/map_screen.dart', old_load, new_load, 'map uses work area instead of GPS-only placeholder')
edit('lib/screens/map_screen.dart',
"""      _origin = origin;
      _destination = destination;
""",
"""      _origin = gpsPoint;
      _mapCenter = mapCenter;
      _destination = destination;
""", 'store GPS and map center separately')
edit('lib/screens/map_screen.dart',
"""    _controller.moveToLocation(origin.latitude, origin.longitude, zoom: 14);

    final points = route?.polylinePoints.map((p) => LatLng(p[0], p[1])).toList() ?? [origin, destination];
    _controller.addPolyline(
      NeshanPolyline(id: 'route', coordinates: points, color: AppColors.primaryTeal, width: 5),
    );
""",
"""    _controller.moveToLocation(mapCenter.latitude, mapCenter.longitude, zoom: 14);

    if (route != null && destination != null) {
      final points = route!.polylinePoints.map((p) => LatLng(p[0], p[1])).toList();
      if (points.length >= 2) {
        _controller.addPolyline(
          NeshanPolyline(id: 'route', coordinates: points, color: AppColors.primaryTeal, width: 5),
        );
      }
    }
""", 'center map on selected work area')
edit('lib/screens/map_screen.dart',
"""              initialCenter: _origin ?? const LatLng(35.7219, 51.3347),
""",
"""              initialCenter: _mapCenter ?? const LatLng(35.6892, 51.3890),
""", 'map initial center')

print('Applied daily work-area geocoding, independent coordinate persistence, mini-map preview and map centering.')
