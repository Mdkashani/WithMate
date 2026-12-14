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
    "lib/screens/map_screen.dart",
    """  Future<void> _load() async {
    final position = await LocationService.getCurrentPosition();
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
    );

    if (!mounted) return;
    setState(() {
      _origin = origin;
      _destination = destination;
      _destinationText = realDest != null ? AppSettingsService.currentTripDestinationText() : null;
      _usingRealDestination = realDest != null;
      _route = route;
      _loading = false;
    });

    await _controller.ready;
    _controller.moveToLocation(origin.latitude, origin.longitude, zoom: 14);

    final points = route?.polylinePoints.map((p) => LatLng(p[0], p[1])).toList() ?? [origin, destination];
    _controller.addPolyline(
      NeshanPolyline(id: 'route', coordinates: points, color: AppColors.primaryTeal, width: 5),
    );
  }""",
    """  Future<void> _load() async {
    final point = await LocationService.getMapCoordinates();
    if (point == null) {
      if (!mounted) return;
      setState(() {
        _origin = null;
        _destination = null;
        _destinationText = null;
        _usingRealDestination = false;
        _route = null;
        _loading = false;
      });
      return;
    }

    final origin = LatLng(point.latitude, point.longitude);
    final realDest = AppSettingsService.currentTripDestination();
    final destination = realDest == null
        ? null
        : LatLng(realDest.latitude, realDest.longitude);
    final route = destination == null
        ? null
        : await NeshanService.getRoute(
            originLat: origin.latitude,
            originLng: origin.longitude,
            destLat: destination.latitude,
            destLng: destination.longitude,
          );

    if (!mounted) return;
    setState(() {
      _origin = origin;
      _destination = destination;
      _destinationText = realDest == null ? null : AppSettingsService.currentTripDestinationText();
      _usingRealDestination = realDest != null;
      _route = route;
      _loading = false;
    });

    await _controller.ready;
    _controller.moveToLocation(origin.latitude, origin.longitude, zoom: 14);
    final points = route?.polylinePoints.map((p) => LatLng(p[0], p[1])).toList();
    if (points != null && points.isNotEmpty) {
      _controller.addPolyline(
        NeshanPolyline(id: 'route', coordinates: points, color: AppColors.primaryTeal, width: 5),
      );
    }
  }""",
    "remove fabricated map origin, destination, and route",
)

edit(
    "lib/screens/map_screen.dart",
    "              initialCenter: _origin ?? const LatLng(35.7219, 51.3347),",
    "              initialCenter: _origin!,",
    "never initialize map with fabricated rider location",
)

edit(
    "lib/screens/map_screen.dart",
    """          NeshanMap(
            mapKey: _mapKey,
            controller: _controller,
            config: NeshanMapConfig(
              initialCenter: _origin!,
              initialZoom: 13,
            ),
            markers: [
              if (_origin != null) NeshanMarker(id: 'origin', latLng: _origin!),
              if (_destination != null) NeshanMarker(id: 'destination', latLng: _destination!),
            ],
          ),""",
    """          if (_origin == null)
            Center(child: Padding(
              padding: const EdgeInsets.all(AppSpacing.xl),
              child: Text(strings.mapLocationUnavailable, textAlign: TextAlign.center),
            ))
          else
            NeshanMap(
              mapKey: _mapKey,
              controller: _controller,
              config: NeshanMapConfig(
                initialCenter: _origin!,
                initialZoom: 13,
              ),
              markers: [
                NeshanMarker(id: 'origin', latLng: _origin!),
                if (_destination != null) NeshanMarker(id: 'destination', latLng: _destination!),
              ],
            ),""",
    "show honest empty state when no location exists",
)

edit(
    "lib/screens/map_screen.dart",
    """          Positioned(
            left: AppSpacing.md,
            right: AppSpacing.md,
            bottom: AppSpacing.md,
            child: _RouteInfoCard(
              route: _route,
              destinationText: _destinationText,
              isRealDestination: _usingRealDestination,
              strings: strings,
              onStart: () {
                // TODO: TtsService.instance.announceRouteStart(...) +
                // start LocationService.watchPosition() to follow the rider.
              },
            ),
          ),""",
    """          if (_destination != null)
            Positioned(
              left: AppSpacing.md,
              right: AppSpacing.md,
              bottom: AppSpacing.md,
              child: _RouteInfoCard(
                route: _route,
                destinationText: _destinationText,
                isRealDestination: _usingRealDestination,
                strings: strings,
                onStart: () {
                  // Live route guidance is a separate follow-up feature.
                },
              ),
            ),""",
    "show route card only for a real destination",
)

edit(
    "lib/utils/app_strings.dart",
    "  String get bestRouteTraffic => _t('بهترین مسیر (نشان - ترافیک لحظه‌ای)', 'Best route (Neshan - live traffic)');",
    "  String get bestRouteTraffic => _t('بهترین مسیر (نشان - ترافیک لحظه‌ای)', 'Best route (Neshan - live traffic)');\n  String get mapLocationUnavailable => _t('موقعیت فعلی در دسترس نیست. GPS را روشن کنید یا یک شهر را دستی انتخاب کنید.', 'Current location is unavailable. Enable GPS or choose a city manually.');",
    "localize honest map location empty state",
)
