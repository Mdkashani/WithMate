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
      ).timeout(const Duration(seconds: 8));
      final result = position;
      if (result != null) {
        final lat = result.latitude;
        final lng = result.longitude;
        if (!lat.isFinite || !lng.isFinite ||
            lat < -90 || lat > 90 || lng < -180 || lng > 180) {
          return null;
        }
        await AppSettingsService.setLastKnownLocation(lat, lng);
      }
      return result;
    } catch (_) {
      return cached;
    }
  }"""
location_start = location.index("  static Future<Position?> getCurrentPosition() async {")
location_end = location.index("\n  static Future<GeoPoint?> getMapCoordinates()", location_start) if "\n  static Future<GeoPoint?> getMapCoordinates()" in location[location_start:] else -1
if location_end < 0:
    candidates = [
        location.find("\n  /// The fallback chain", location_start),
        location.find("\n  static Future<GeoPoint>", location_start),
        location.find("\n  static Future<void>", location_start),
    ]
    location_end = min([x for x in candidates if x >= 0], default=-1)
if location_end < 0:
    raise SystemExit("Runtime UX could not locate the end of getCurrentPosition")
location = location[:location_start] + new_location + location[location_end:]
location_path.write_text(location, encoding="utf-8")


# 3. Map must render from a cached/manual coordinate immediately. GPS and
# routing enrich it asynchronously; neither is allowed to hold the map
# behind an indefinite spinner.
map_path = root / "lib/screens/map_screen.dart"
map_source = map_path.read_text(encoding="utf-8")
start = map_source.index("  Future<void> _load() async {")
end = map_source.index("\n  @override\n  Widget build", start)
new_load = """  bool _routeLoading = false;
  String? _mapError;

  Future<void> _load() async {
    final storedOrigin = AppSettingsService.currentTripOrigin();
    final cached = AppSettingsService.lastKnownLocation() ??
        AppSettingsService.manualCityCoords() ??
        const GeoPoint(35.6892, 51.3890);
    final initial = storedOrigin ?? cached;
    final initialOrigin = LatLng(initial.latitude, initial.longitude);
    final storedStops = AppSettingsService.currentTripStops();
    final legacyDestination = AppSettingsService.currentTripDestination();
    final stops = storedStops.isNotEmpty ? storedStops :
        (legacyDestination == null ? <Map<String, dynamic>>[] : [
          {'order': 1, 'name': AppSettingsService.currentTripDestinationText() ?? 'مقصد',
           'lat': legacyDestination.latitude, 'lng': legacyDestination.longitude},
        ]);

    if (mounted) {
      setState(() {
        _origin = initialOrigin;
        _stops = stops;
        _route = null;
        _loading = false;
        _routeLoading = _mapKey.isNotEmpty && stops.isNotEmpty;
        _complete = false;
        _message = stops.isEmpty ? 'هنوز مقصد فعالی ثبت نشده است.' : null;
        _mapError = _mapKey.isEmpty
            ? 'کلید Web نقشه نشان تنظیم نشده است.'
            : null;
      });
    }
    if (_mapKey.isEmpty) return;

    try {
      await _controller.ready.timeout(const Duration(seconds: 12));
      _controller.moveToLocation(initial.latitude, initial.longitude, zoom: 14);
    } catch (_) {
      if (mounted) setState(() {
        _mapError = 'نقشه در زمان مجاز آماده نشد؛ اتصال اینترنت و کلید Web نشان را بررسی کن.';
        _routeLoading = false;
      });
      return;
    }

    // Use cached coordinates immediately; ask for a fresh GPS fix without
    // blocking map startup or losing the rider's last valid location.
    var origin = initialOrigin;
    if (storedOrigin == null) {
      final gps = await LocationService.getCurrentPosition()
          .timeout(const Duration(seconds: 9), onTimeout: () => null);
      if (gps != null) {
        origin = LatLng(gps.latitude, gps.longitude);
        if (mounted) setState(() => _origin = origin);
        _controller.moveToLocation(origin.latitude, origin.longitude, zoom: 14);
      }
    }

    final points = <List<double>>[];
    var distance = 0.0;
    var duration = 0.0;
    var failed = false;
    var from = origin;
    for (final stop in stops) {
      final lat = (stop['lat'] as num?)?.toDouble();
      final lng = (stop['lng'] as num?)?.toDouble();
      if (lat == null || lng == null) { failed = true; break; }
      final to = LatLng(lat, lng);
      NeshanRoute? leg;
      try {
        leg = await NeshanService.getRoute(
          originLat: from.latitude, originLng: from.longitude,
          destLat: to.latitude, destLng: to.longitude,
        ).timeout(const Duration(seconds: 8));
      } catch (_) {
        leg = null;
      }
      if (leg == null || leg.distanceMeters <= 0 || leg.durationSeconds <= 0) {
        failed = true;
        break;
      }
      distance += leg.distanceMeters;
      duration += leg.durationSeconds;
      for (final p in [...leg.polylinePoints, [to.latitude, to.longitude]]) {
        if (points.isEmpty || points.last[0] != p[0] || points.last[1] != p[1]) {
          points.add(p);
        }
      }
      from = to;
    }

    final route = points.length >= 2 && distance > 0
        ? NeshanRoute(distanceMeters: distance, durationSeconds: duration, polylinePoints: points)
        : null;
    if (!mounted) return;
    setState(() {
      _origin = origin;
      _route = route;
      _routeLoading = false;
      _complete = stops.isNotEmpty && route != null && !failed;
      _message = stops.isEmpty ? 'هنوز مقصد فعالی ثبت نشده است.'
          : failed ? 'بخشی از مسیر در نشان محاسبه نشد؛ نقشه همچنان قابل استفاده است.' : null;
    });
    _controller.clearPolylines();
    if (route != null) {
      _controller.updatePolylines([
        NeshanPolyline(
          id: 'withmate-multi-stop-route',
          coordinates: route.polylinePoints.map((p) => LatLng(p[0], p[1])).toList(),
          color: AppColors.primaryTeal,
          width: 5,
        ),
      ]);
    }
  }

  Future<void> _locateMe() async {
    final gps = await LocationService.getCurrentPosition()
        .timeout(const Duration(seconds: 9), onTimeout: () => null);
    if (!mounted) return;
    if (gps == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('موقعیت تازه دریافت نشد؛ آخرین موقعیت ذخیره‌شده نمایش داده می‌شود.')),
      );
      return;
    }
    final point = LatLng(gps.latitude, gps.longitude);
    setState(() => _origin = point);
    try {
      await _controller.ready.timeout(const Duration(seconds: 5));
      _controller.moveToLocation(point.latitude, point.longitude, zoom: 16);
    } catch (_) {}
  }
"""
map_source = map_source[:start] + new_load + map_source[end:]
# Add a map recenter action and honest loading/error states.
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
  "        NeshanMap(\n          mapKey:",
  "        if (_mapKey.isNotEmpty) NeshanMap(\n          mapKey:",
  1
)
loading_anchor = """        if (_loading) const Positioned.fill(
          child: Center(child: CircularProgressIndicator(color: AppColors.primaryTeal))),"""
map_source = map_source.replace(
  loading_anchor,
  """        if (_mapKey.isEmpty) const Positioned.fill(
          child: Center(child: Padding(
            padding: EdgeInsets.all(24),
            child: Text('کلید Web نقشه نشان تنظیم نشده است.',
              textAlign: TextAlign.center,
              style: TextStyle(color: Colors.white)),
          )),
        ),
        if (_loading) const Positioned.fill(
          child: Center(child: CircularProgressIndicator(color: AppColors.primaryTeal))),
        if (_mapError != null) Positioned(
          top: 12, left: 12, right: 12,
          child: _MapStatusBanner(message: _mapError!, isError: true),
        ),
        if (_routeLoading || _message != null) Positioned(
          top: _mapError == null ? 12 : 68, left: 12, right: 12,
          child: _MapStatusBanner(
            message: _routeLoading ? 'نقشه آماده است؛ در حال محاسبه مسیر...' : _message!,
            isError: !_routeLoading && _message != null && !_message!.contains('هنوز مقصد'),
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


# 5. Make the field-confirmation interaction recoverable. A Hive/bridge
# exception must be visible instead of leaving the bubble looking dead.
overlay_path = root / "lib/overlay/profitability_overlay.dart"
overlay = overlay_path.read_text(encoding="utf-8")
if "bool _confirmBusy = false;" not in overlay:
    anchor = "  String _confirmField = 'origin';"
    if anchor not in overlay:
        raise SystemExit("Overlay confirmation state anchor missing")
    overlay = overlay.replace(
        anchor,
        anchor + "\n  bool _confirmBusy = false;\n  String? _confirmError;",
        1,
    )

start_confirm = overlay.index("  Future<void> _confirmTap(")
end_confirm = overlay.index("\n  /// Reason is", start_confirm)
new_confirm = """  Future<void> _confirmTap(ExtractedTextBlock block, Size screenSize) async {
    if (_confirmBusy || _confirmPackage == null) return;
    final value = block.text.trim();
    if (value.isEmpty) return;
    setState(() {
      _confirmBusy = true;
      _confirmError = null;
    });

    final field = _confirmField;
    final package = _confirmPackage ?? 'unknown';
    final xRatio = (block.left + block.right) / 2 / screenSize.width;
    final yRatio = (block.top + block.bottom) / 2 / screenSize.height;
    final shouldLearn = field != 'destination' || _selectedDestinations.isEmpty;
    var finished = false;

    try {
      if (field == 'origin') {
        _selectedOfferFields['origin'] = value;
        setState(() => _confirmField = 'destination');
        await FlutterOverlayWindow.shareData({
          'type': 'offerDraft',
          'package': package,
          'origin': value,
          'destinations': _selectedDestinations,
        });
      } else if (field == 'destination') {
        setState(() {
          if (!_selectedDestinations.contains(value)) {
            _selectedDestinations.add(value);
          }
        });
        await FlutterOverlayWindow.shareData({
          'type': 'offerDraft',
          'package': package,
          'origin': _selectedOfferFields['origin'],
          'destinations': List<String>.from(_selectedDestinations),
        });
      } else {
        _selectedOfferFields['fare'] = value;
        final stops = List<String>.from(_selectedDestinations);
        final payload = {
          'package': package,
          'origin': _selectedOfferFields['origin'],
          'destination': stops.join(' ← '),
          'destinations': stops,
          'fare': value,
        };
        await FlutterOverlayWindow.shareData({'type': 'offerDraft', ...payload});
        await FlutterOverlayWindow.shareData({'type': 'confirmedOffer', ...payload});
        finished = true;
      }

      if (shouldLearn && package != 'unknown') {
        try {
          await _templateLearning.confirmField(
            appPackage: package,
            fieldType: field,
            xRatio: xRatio,
            yRatio: yRatio,
          );
          await FlutterOverlayWindow.shareData({
            'type': 'templateFieldConfirmed',
            'package': package,
            'fieldType': field,
            'xRatio': xRatio,
            'yRatio': yRatio,
          });
        } catch (learningError) {
          if (mounted) {
            setState(() => _confirmError =
                'ثبت الگوی تشخیص انجام نشد؛ انتخاب فعلی حفظ شد.');
          }
        }
      }

      if (finished && mounted) {
        final stops = List<String>.from(_selectedDestinations);
        setState(() {
          _destination = stops.join(' ← ');
          _fare = _parseNumber(_selectedOfferFields['fare']);
          _etaMinutes = null;
          _distanceKm = null;
          _pickupEtaMinutes = null;
          _routeStatus = null;
          _routeMessage = null;
          _routePoints = [];
          _routeStopPoints = [];
          _rank = null;
          _confirmPackage = null;
          _confirmBlocks = null;
        });
        _setMode(OverlayPanelMode.analysis);
      }
    } catch (error) {
      if (mounted) {
        setState(() => _confirmError =
            'ثبت انتخاب انجام نشد. دوباره تلاش کن. (' + error.runtimeType.toString() + ')');
      }
    } finally {
      if (mounted) setState(() => _confirmBusy = false);
    }
  }

  void _continueDestinationSelection() {
    final origin = _selectedOfferFields['origin']?.trim();
    if (origin == null || origin.isEmpty || _selectedDestinations.isEmpty) {
      setState(() => _confirmField =
          origin == null || origin.isEmpty ? 'origin' : 'destination');
      return;
    }
    setState(() {
      _selectedOfferFields['destination'] = _selectedDestinations.join(' ← ');
      _confirmField = 'fare';
    });
    FlutterOverlayWindow.shareData({
      'type': 'offerDraft',
      'package': _confirmPackage ?? 'unknown',
      'origin': origin,
      'destinations': List<String>.from(_selectedDestinations),
    });
  }
"""
overlay = overlay[:start_confirm] + new_confirm + overlay[end_confirm:]

# Persian and Arabic numerals must parse in the bubble just as they do in
# the background trip-session service.
old_parse = """  double? _parseNumber(String? raw) {
    if (raw == null) return null;
    final digitsOnly = raw.replaceAll(RegExp(r'[^0-9.]'), '');
    if (digitsOnly.isEmpty) return null;
    return double.tryParse(digitsOnly);
  }"""
new_parse = """  double? _parseNumber(String? raw) {
    if (raw == null) return null;
    const fa = '۰۱۲۳۴۵۶۷۸۹';
    const ar = '٠١٢٣٤٥٦٧٨٩';
    var normalized = raw;
    for (var i = 0; i < 10; i++) {
      normalized = normalized.replaceAll(fa[i], '$i').replaceAll(ar[i], '$i');
    }
    normalized = normalized.replaceAll('٬', '').replaceAll(',', '');
    final digitsOnly = normalized.replaceAll(RegExp(r'[^0-9.]'), '');
    if (digitsOnly.isEmpty || '.'.allMatches(digitsOnly).length > 1) return null;
    return double.tryParse(digitsOnly);
  }"""
if "const fa = '۰۱۲۳۴۵۶۷۸۹';" not in overlay:
    if old_parse not in overlay:
        raise SystemExit("Overlay numeric parser anchor missing")
    overlay = overlay.replace(old_parse, new_parse, 1)

# Reset transient state whenever a fresh template-learning prompt arrives.
overlay = overlay.replace(
    "_confirmField = 'origin';\n          _selectedOfferFields.clear();",
    "_confirmField = 'origin';\n          _selectedOfferFields.clear();\n          _confirmBusy = false;\n          _confirmError = null;",
    1,
)

# Pass busy/error state into the prompt panel.
# Thread the transient state through the expanded multi-stop analysis widget.
overlay = overlay.replace(
    "                onContinueDestinationSelection: _continueDestinationSelection,\n                onClose: _closeAnalysis,",
    "                onContinueDestinationSelection: _continueDestinationSelection,\n                confirmBusy: _confirmBusy,\n                confirmError: _confirmError,\n                onClose: _closeAnalysis,",
    1,
)
overlay = overlay.replace(
    "  final VoidCallback onContinueDestinationSelection;",
    "  final VoidCallback onContinueDestinationSelection;\n  final bool confirmBusy;\n  final String? confirmError;",
    1,
)
overlay = overlay.replace(
    "required this.onContinueDestinationSelection, required this.onClose, required this.onReject,",
    "required this.onContinueDestinationSelection, required this.confirmBusy, required this.confirmError, required this.onClose, required this.onReject,",
    1,
)
overlay = overlay.replace(
    "_ConfirmationPanel(blocks: blocks!, activeField: activeField, onTap: onConfirmTap,\n                selectedDestinations: selectedDestinations, onContinue: onContinueDestinationSelection)",
    "_ConfirmationPanel(blocks: blocks!, activeField: activeField, onTap: onConfirmTap,\n                selectedDestinations: selectedDestinations, onContinue: onContinueDestinationSelection,\n                busy: confirmBusy, error: confirmError)",
    1,
)
overlay = overlay.replace(
    "activeField: _confirmField,\n                onTap: _confirmTap,",
    "activeField: _confirmField,\n                busy: _confirmBusy,\n                error: _confirmError,\n                onTap: _confirmTap,",
    1,
)
overlay = overlay.replace(
    "  final String activeField;\n  final Future<void> Function(ExtractedTextBlock block, Size screenSize) onTap;",
    "  final String activeField;\n  final bool busy;\n  final String? error;\n  final Future<void> Function(ExtractedTextBlock block, Size screenSize) onTap;",
    1,
)
old_panel_ctor = """  const _ConfirmationPanel({
    required this.blocks, required this.activeField, required this.onTap,
    required this.selectedDestinations, required this.onContinue,
  });"""
new_panel_ctor = """  const _ConfirmationPanel({
    required this.blocks, required this.activeField, required this.onTap,
    required this.selectedDestinations, required this.onContinue,
    required this.busy, required this.error,
  });"""
if new_panel_ctor.strip() not in overlay:
    if old_panel_ctor.strip() in overlay:
        overlay = overlay.replace(old_panel_ctor, new_panel_ctor, 1)
    else:
        overlay = overlay.replace(
            "const _ConfirmationPanel({required this.blocks, required this.activeField, required this.onTap});",
            "const _ConfirmationPanel({required this.blocks, required this.activeField, required this.onTap, required this.selectedDestinations, required this.onContinue, required this.busy, required this.error});",
            1,
        )
overlay = overlay.replace(
    "onPressed: onContinue,",
    "onPressed: busy ? null : onContinue,",
    1,
)
overlay = overlay.replace(
    "          const SizedBox(height: AppSpacing.sm),\n          ConstrainedBox(",
    """          if (error != null) ...[
            const SizedBox(height: 6),
            Text(error!, style: const TextStyle(color: Color(0xFFFF8A80), fontSize: 10)),
          ],
          if (busy) ...[
            const SizedBox(height: 8),
            const LinearProgressIndicator(minHeight: 3, color: AppColors.accentOrange),
          ],
          const SizedBox(height: AppSpacing.sm),
          ConstrainedBox(""",
    1,
)
overlay = overlay.replace(
    "onTap: () => onTap(b, screenSize),",
    "onTap: busy ? null : () => onTap(b, screenSize),",
    1,
)
overlay_path.write_text(overlay, encoding="utf-8")

print("Added recoverable confirmation taps and Persian-number parsing.")
