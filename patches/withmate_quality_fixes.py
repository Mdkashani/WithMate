from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

def edit(path, old, new, label):
    file = root / path
    source = file.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit(f"Patch anchor not found: {label} ({path})")
    file.write_text(source.replace(old, new, 1), encoding="utf-8")
    print(f"Patched {path}: {label}")

edit(
    "lib/services/app_settings_service.dart",
    """  static GeoPoint? lastKnownLocation() {
    final lat = _box.get('lastLat') as double?;
    final lon = _box.get('lastLon') as double?;
    if (lat == null || lon == null) return null;
    return GeoPoint(lat, lon);
  }""",
    """  static GeoPoint? lastKnownLocation() {
    final lat = (_box.get('lastLat') as num?)?.toDouble();
    final lon = (_box.get('lastLon') as num?)?.toDouble();
    if (!_isValidCoordinate(lat, lon)) return null;
    return GeoPoint(lat!, lon!);
  }""",
    "validate last-known coordinates",
)

edit(
    "lib/services/app_settings_service.dart",
    """  static GeoPoint? manualCityCoords() {
    final lat = _box.get('manualCityLat') as double?;
    final lon = _box.get('manualCityLon') as double?;
    if (lat == null || lon == null) return null;
    return GeoPoint(lat, lon);
  }""",
    """  static GeoPoint? manualCityCoords() {
    // An empty name is the explicit "use live GPS" sentinel. Its stored
    // 0,0 coordinates must never be treated as a real manual location.
    if ((manualCityName() ?? '').trim().isEmpty) return null;
    final lat = (_box.get('manualCityLat') as num?)?.toDouble();
    final lon = (_box.get('manualCityLon') as num?)?.toDouble();
    if (!_isValidCoordinate(lat, lon)) return null;
    return GeoPoint(lat!, lon!);
  }

  static bool _isValidCoordinate(double? latitude, double? longitude) =>
      latitude != null &&
      longitude != null &&
      latitude.isFinite &&
      longitude.isFinite &&
      latitude >= -90 &&
      latitude <= 90 &&
      longitude >= -180 &&
      longitude <= 180;""",
    "reject cleared or out-of-range manual coordinates",
)

edit(
    "lib/services/location_service.dart",
    """  static Future<Position?> getCurrentPosition() async {
    final ok = await ensurePermission();
    if (!ok) return null;
    final position = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
    );
    await AppSettingsService.setLastKnownLocation(position.latitude, position.longitude);
    return position;
  }""",
    """  static Future<Position?> getCurrentPosition() async {
    try {
      final ok = await ensurePermission();
      if (!ok) return null;
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
      ).timeout(const Duration(seconds: 12));
      final lat = position.latitude;
      final lon = position.longitude;
      if (!lat.isFinite || !lon.isFinite || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
        return null;
      }
      await AppSettingsService.setLastKnownLocation(lat, lon);
      return position;
    } catch (_) {
      // Permission revocation, provider failure, and GPS timeout are normal
      // fallback conditions; they must not crash the map or weather screen.
      return null;
    }
  }

  /// Map location is intentionally nullable: unlike weather, a map must not
  /// pretend that a hard-coded city or an offset coordinate is the rider.
  static Future<GeoPoint?> getMapCoordinates() async {
    final live = await getCurrentPosition();
    if (live != null) return GeoPoint(live.latitude, live.longitude);
    return AppSettingsService.manualCityCoords() ??
        AppSettingsService.lastKnownLocation();
  }""",
    "make GPS failures recoverable and expose honest map location",
)

edit(
    "lib/services/trip_session_service.dart",
    """  void handleNeshanReading(List<String> texts) {
    final minutes = _extractMinutes(texts);
    if (minutes == null) return;
    final km = _extractKm(texts);

    if (_phase == _SessionPhase.offerSeen) {
      _timeToOriginMin = minutes;
      _distanceToOriginKm = km;
      _phase = _SessionPhase.originTimingDone;
    } else if (_phase == _SessionPhase.awaitingDestinationReading) {
      _finishSession(timeToDestinationMin: minutes, distanceToDestinationKm: km);
    }
  }""",
    """  Future<void> handleNeshanReading(List<String> texts) async {
    final minutes = _extractMinutes(texts);
    if (minutes == null) return;
    final km = _extractKm(texts);

    if (_phase == _SessionPhase.offerSeen) {
      _timeToOriginMin = minutes;
      _distanceToOriginKm = km;
      _phase = _SessionPhase.originTimingDone;
    } else if (_phase == _SessionPhase.awaitingDestinationReading) {
      await _finishSession(timeToDestinationMin: minutes, distanceToDestinationKm: km);
    }
  }""",
    "await Neshan trip completion",
)

edit(
    "lib/services/trip_session_service.dart",
    "  void _finishSession({required double timeToDestinationMin, double? distanceToDestinationKm}) {",
    "  Future<void> _finishSession({required double timeToDestinationMin, double? distanceToDestinationKm}) async {",
    "make trip completion asynchronous",
)

edit(
    "lib/services/trip_session_service.dart",
    """    DatabaseService.addTrip(trip);
    _tripRankedController.add(trip);
    _reset();""",
    """    // Publish and reset only after Hive confirms the trip was persisted.
    await DatabaseService.addTrip(trip);
    _tripRankedController.add(trip);
    _reset();""",
    "persist trip before publishing and resetting",
)

edit(
    "lib/main.dart",
    "      TripSessionService.instance.handleNeshanReading(blocks.map((b) => b.text).toList());",
    "      await TripSessionService.instance.handleNeshanReading(blocks.map((b) => b.text).toList());",
    "await trip-session persistence from accessibility callback",
)

edit(
    "lib/services/notification_service.dart",
    "      matchDateTimeComponents: DateTimeComponents.time, // repeats daily at this time",
    "      uiLocalNotificationDateInterpretation: UILocalNotificationDateInterpretation.absoluteTime,\\n      matchDateTimeComponents: DateTimeComponents.time, // repeats daily at this time",
    "match flutter_local_notifications 17.x zonedSchedule API",
)
