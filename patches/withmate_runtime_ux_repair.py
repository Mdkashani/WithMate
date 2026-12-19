from pathlib import Path
import sys

root = Path(sys.argv[1])

def patch(path, old, new, label):
    p = root / path
    if not p.exists():
        raise SystemExit("Missing runtime UX target: " + path)
    source = p.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit("Runtime UX anchor not found: " + label + " (" + path + ")")
    p.write_text(source.replace(old, new, 1), encoding="utf-8")

# 1. The floating window must accept taps. defaultFlag explicitly disables
# key focus; focusPointer is the package's documented interactive mode.
patch(
    "lib/services/overlay_service.dart",
    "flag: OverlayFlag.defaultFlag,",
    "flag: OverlayFlag.focusPointer,",
    "enable touch interaction on the floating bubble",
)

# 2. Bound GPS acquisition and preserve a cached fix if a fresh fix is slow.
location_path = root / "lib/services/location_service.dart"
location = location_path.read_text(encoding="utf-8")
old_location = """  static Future<Position?> getCurrentPosition() async {
    final ok = await ensurePermission();
    if (!ok) return null;
    final position = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
    );
    await AppSettingsService.setLastKnownLocation(position.latitude, position.longitude);
    return position;
  }"""
new_location = """  static Future<Position?> getCurrentPosition() async {
    Position? cached;
    try {
      cached = await Geolocator.getLastKnownPosition()
          .timeout(const Duration(seconds: 2));
    } catch (_) {}

    try {
      final ok = await ensurePermission()
          .timeout(const Duration(seconds: 5), onTimeout: () => false);
      if (!ok) return cached;
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
          timeLimit: Duration(seconds: 7),
        ),
      ).timeout(const Duration(seconds: 8), onTimeout: () => cached);
      final result = position ?? cached;
      if (result != null) {
        await AppSettingsService.setLastKnownLocation(
          result.latitude, result.longitude,
        );
      }
      return result;
    } catch (_) {
      return cached;
    }
  }"""
if new_location not in location:
    if old_location not in location:
        raise SystemExit("Runtime UX anchor not found: bounded GPS lookup")
    location_path.write_text(location.replace(old_location, new_location, 1), encoding="utf-8")

# 3. Map must render from a cached/manual coordinate immediately. GPS and
# routing enrich it asynchronously; neither is allowed to hold the map
# behind an indefinite spinner.
map_path = root / "lib/screens/map_screen.dart"
map_source = map_path.read_text(encoding="utf-8")
start = map_source.index("  Future<void> _load() async {")
end = map_source.index("\n  @override\n  Widget build", start)
new_load = """  bool _routeLoading = false;
  String? _mapError;
  String? _routeError;

  Future<void> _load() async {
    final cached = AppSettingsService.lastKnownLocation() ??
        AppSettingsService.manualCityCoords() ??
        const GeoPoint(35.6892, 51.3890);
    final initial = LatLng(cached.latitude, cached.longitude);
    final realDest = AppSettingsService.currentTripDestination();
    final destination = realDest != null
        ? LatLng(realDest.latitude, realDest.longitude)
        : LatLng(initial.latitude + 0.01, initial.longitude + 0.02);

    if (mounted) {
      setState(() {
        _origin = initial;
        _destination = destination;
        _destinationText = realDest != null
            ? AppSettingsService.currentTripDestinationText()
            : null;
        _usingRealDestination = realDest != null;
        _loading = false;
        _routeLoading = true;
        _mapError = _mapKey.isEmpty
            ? 'کلید نقشه نشان در این نسخه تنظیم نشده است.'
            : null;
        _routeError = null;
      });
    }

    if (_mapKey.isEmpty) {
      if (mounted) setState(() {
        _routeLoading = false;
        _routeError = 'برای نمایش نقشه، کلید Web نشان لازم است.';
      });
      return;
    }

    try {
      await _controller.ready.timeout(const Duration(seconds: 12));
      _controller.moveToLocation(initial.latitude, initial.longitude, zoom: 14);
    } catch (_) {
      if (mounted) setState(() => _mapError =
          'نقشه در زمان مجاز آماده نشد؛ اتصال اینترنت و کلید Web نشان را بررسی کن.');
      if (mounted) setState(() => _routeLoading = false);
      return;
    }

    // A cached centre is already visible. A fresh GPS fix only recentres it.
    final position = await LocationService.getCurrentPosition()
        .timeout(const Duration(seconds: 9), onTimeout: () => null);
    if (!mounted) return;
    final origin = position == null
        ? initial
        : LatLng(position.latitude, position.longitude);
    setState(() => _origin = origin);
    _controller.moveToLocation(origin.latitude, origin.longitude, zoom: 14);

    final latestDestination = AppSettingsService.currentTripDestination();
    final target = latestDestination == null
        ? destination
        : LatLng(latestDestination.latitude, latestDestination.longitude);
    if (mounted) setState(() {
      _destination = target;
      _destinationText = latestDestination == null
          ? null
          : AppSettingsService.currentTripDestinationText();
      _usingRealDestination = latestDestination != null;
    });

    try {
      final route = await NeshanService.getRoute(
        originLat: origin.latitude,
        originLng: origin.longitude,
        destLat: target.latitude,
        destLng: target.longitude,
      ).timeout(const Duration(seconds: 9));
      if (!mounted) return;
      setState(() {
        _route = route;
        _routeLoading = false;
        _routeError = route == null
            ? 'مسیر دریافت نشد؛ موقعیت و دسترسی سرویس مسیریابی را بررسی کن.'
            : null;
      });
      if (route != null) {
        final points = route.polylinePoints
            .map((p) => LatLng(p[0], p[1])).toList();
        _controller.updatePolylines([
          NeshanPolyline(
            id: 'route',
            coordinates: points.length >= 2 ? points : [origin, target],
            color: AppColors.primaryTeal,
            width: 5,
          ),
        ]);
      }
    } catch (_) {
      if (mounted) setState(() {
        _routeLoading = false;
        _routeError = 'درخواست مسیر بیش از حد طول کشید؛ نقشه همچنان قابل استفاده است.';
      });
    }
  }

  Future<void> _locateMe() async {
    final position = await LocationService.getCurrentPosition()
        .timeout(const Duration(seconds: 9), onTimeout: () => null);
    if (!mounted) return;
    if (position == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('موقعیت تازه دریافت نشد؛ آخرین موقعیت ذخیره‌شده نمایش داده می‌شود.')),
      );
      return;
    }
    final point = LatLng(position.latitude, position.longitude);
    setState(() => _origin = point);
    try {
      await _controller.ready.timeout(const Duration(seconds: 5));
      _controller.moveToLocation(point.latitude, point.longitude, zoom: 16);
    } catch (_) {}
  }
"""
map_source = map_source.slice(0, start) + new_load + map_source.slice(end)
# Add an explicit map-key / map-load error state and a recenter control.
map_source = map_source.replace(
  "appBar: AppBar(title: Text(strings.smartMap)),",
  """appBar: AppBar(
        title: Text(strings.smartMap),
        actions: [
          IconButton(
            tooltip: 'مکان‌یابی مجدد',
            onPressed: _locateMe,
            icon: const Icon(Icons.my_location),
          ),
        ],
      ),""",
  1
)
map_source = map_source.replace(
  "if (_loading) const Positioned.fill(child: Center(child: CircularProgressIndicator(color: AppColors.primaryTeal))),",
  """if (_loading) const Positioned.fill(
            child: Center(child: CircularProgressIndicator(color: AppColors.primaryTeal)),
          ),
          if (_mapError != null) Positioned(
            top: 12, left: 12, right: 12,
            child: _MapStatusBanner(message: _mapError!, isError: true),
          ),
          if (_routeLoading || _routeError != null) Positioned(
            top: _mapError == null ? 12 : 68, left: 12, right: 12,
            child: _MapStatusBanner(
              message: _routeLoading ? 'نقشه آماده است؛ در حال محاسبه مسیر...' : _routeError!,
              isError: _routeError != null,
            ),
          ),""",
  1
)
# The map card remains usable while route data is unavailable.
map_source = map_source.replace(
  "class _RouteInfoCard extends StatelessWidget {",
  """class _MapStatusBanner extends StatelessWidget {
  final String message;
  final bool isError;
  const _MapStatusBanner({required this.message, required this.isError});

  @override
  Widget build(BuildContext context) {
    return Material(
      color: isError ? AppColors.errorRed.withOpacity(0.94) : AppColors.darkNavy.withOpacity(0.92),
      borderRadius: BorderRadius.circular(12),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        child: Text(message, textAlign: TextAlign.center,
          style: const TextStyle(color: Colors.white, fontSize: 12)),
      ),
    );
  }
}

class _RouteInfoCard extends StatelessWidget {""",
  1
)
map_path.write_text(map_source, encoding="utf-8")

print("Applied interactive overlay, bounded GPS, and non-blocking map startup.")


# 4. Give the dashboard a real branded hero surface, not only a recoloured
# theme. Keep the existing navigation and business logic unchanged.
dashboard_path = root / "lib/screens/dashboard_screen.dart"
dashboard = dashboard_path.read_text(encoding="utf-8")
logo_import = "import '../widgets/withmate_logo.dart';"
if logo_import not in dashboard:
    anchor = "import '../utils/constants.dart';"
    if anchor not in dashboard:
        raise SystemExit("Dashboard design anchor missing: constants import")
    dashboard = dashboard.replace(anchor, anchor + "\n" + logo_import, 1)
old_welcome = "Text(strings.welcomeMessage, style: TextStyle(color: onBg, fontSize: 16)),"
new_welcome = """Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  colors: [AppColors.darkNavy, AppColors.primaryTeal],
                  begin: Alignment.centerRight,
                  end: Alignment.bottomLeft,
                ),
                borderRadius: BorderRadius.circular(22),
                boxShadow: [
                  BoxShadow(
                    color: AppColors.primaryTeal.withOpacity(0.18),
                    blurRadius: 18,
                    offset: const Offset(0, 7),
                  ),
                ],
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          strings.dashboardTitle,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 20,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          strings.welcomeMessage,
                          style: const TextStyle(
                            color: Colors.white70,
                            fontSize: 12,
                            height: 1.5,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 12),
                  const WithMateLogo(size: 62),
                ],
              ),
            ),"""
if new_welcome not in dashboard:
    if old_welcome not in dashboard:
        raise SystemExit("Dashboard design anchor missing: welcome header")
    dashboard = dashboard.replace(old_welcome, new_welcome, 1)
dashboard_path.write_text(dashboard, encoding="utf-8")

print("Applied interactive overlay, bounded GPS, non-blocking map startup, and branded dashboard hero.")
