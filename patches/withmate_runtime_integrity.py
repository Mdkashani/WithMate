"""Apply narrowly-scoped runtime integrity fixes to the WithMate source tree.

This patch verifies onboarding persistence and removes synthetic map
destinations/straight-line route fallbacks.
"""
from pathlib import Path
import sys


def replace_dart_method(source: str, signature: str, replacement: str) -> str:
    start = source.find(signature)
    if start < 0:
        raise SystemExit(f"Patch anchor not found: {signature}")
    brace = source.find('{', start)
    if brace < 0:
        raise SystemExit(f"Method body not found: {signature}")
    depth = 0
    state = "code"
    escaped = False
    i = brace
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if state == "line_comment":
            if ch == "\n": state = "code"
        elif state == "block_comment":
            if ch == "*" and nxt == "/":
                state = "code"
                i += 1
        elif state in ("single", "double"):
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif (state == "single" and ch == "'") or (state == "double" and ch == '"'):
                state = "code"
        else:
            if ch == "/" and nxt == "/":
                state = "line_comment"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block_comment"
                i += 1
            elif ch == "'":
                state = "single"
            elif ch == '"':
                state = "double"
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return source[:start] + replacement + source[i + 1:]
        i += 1
    raise SystemExit(f"Unbalanced method body: {signature}")


def patch_onboarding(source: str) -> str:
    if 'bool _isFinishing = false;' not in source:
        anchor = '  int _currentStep = 0;'
        if anchor not in source:
            raise SystemExit('Onboarding state anchor not found')
        source = source.replace(anchor, anchor + '\n  bool _isFinishing = false;', 1)

    replacement = '''  Future<void> _finishOnboarding() async {
    if (_isFinishing) return;
    if (!_canGoNext()) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(AppStrings.of(context).completeThisStep)),
      );
      return;
    }

    setState(() => _isFinishing = true);
    try {
      final profile = UserProfile(
        name: _nameController.text.trim(),
        country: _countryController.text.trim(),
        city: _cityController.text.trim(),
        incomeGoalType: _incomeGoalType,
        incomeGoalAmount: double.tryParse(_incomeGoalAmountController.text.trim()) ?? 0.0,
        debtAmount: double.tryParse(_debtAmountController.text.trim()) ?? 0.0,
        dailyRepayment: double.tryParse(_dailyRepaymentController.text.trim()) ?? 0.0,
        workArea: _workAreaController.text.trim(),
        workStartHour: _workStartHour,
        workEndHour: _workEndHour,
        onboardingCompleted: true,
      );

      final box = Hive.box<UserProfile>(HiveBoxes.userProfile);
      await box.put('profile', profile);
      await box.flush();
      final savedProfile = box.get('profile');
      if (savedProfile?.onboardingCompleted != true) {
        throw StateError('Saved profile did not pass onboarding verification.');
      }

      if (!mounted) return;
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const DashboardScreen()),
      );
    } catch (error, stackTrace) {
      debugPrint('WithMate onboarding completion failed: $error');
      debugPrintStack(stackTrace: stackTrace);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('ذخیره اطلاعات کامل نشد. دوباره تلاش کنید.')),
      );
    } finally {
      if (mounted) setState(() => _isFinishing = false);
    }
  }'''
    source = replace_dart_method(source, '  Future<void> _finishOnboarding() async', replacement)
    source = source.replace('              onPressed: _goNext,', '              onPressed: _isFinishing ? null : _goNext,', 1)
    source = source.replace('''              child: Text(
                _currentStep == _totalSteps - 1 ? strings.startButton : strings.next,
                style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16),
              ),''', '''              child: _isFinishing
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                    )
                  : Text(
                      _currentStep == _totalSteps - 1 ? strings.startButton : strings.next,
                      style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16),
                    ),''', 1)
    return source


def patch_map_screen(source: str) -> str:
    replacement = '''  Future<void> _load() async {
    if (mounted) setState(() => _loading = true);

    Position? position;
    try {
      position = await LocationService.getCurrentPosition();
    } catch (error) {
      debugPrint('WithMate map location unavailable: $error');
    }
    final origin = position == null
        ? null
        : LatLng(position.latitude, position.longitude);
    final realDest = AppSettingsService.currentTripDestination();
    final destination = realDest == null
        ? null
        : LatLng(realDest.latitude, realDest.longitude);

    NeshanRoute? route;
    if (origin != null && destination != null && NeshanConfig.apiKey.isNotEmpty) {
      route = await NeshanService.getRoute(
        originLat: origin.latitude,
        originLng: origin.longitude,
        destLat: destination.latitude,
        destLng: destination.longitude,
      );
    }

    if (!mounted) return;
    setState(() {
      _origin = origin;
      _destination = destination;
      _destinationText = realDest == null
          ? null
          : AppSettingsService.currentTripDestinationText();
      _usingRealDestination = realDest != null;
      _route = route;
      _loading = false;
    });

    await _controller.ready;
    if (origin != null) {
      _controller.moveToLocation(origin.latitude, origin.longitude, zoom: 14);
    }
    if (route != null && route.polylinePoints.isNotEmpty) {
      final points = route.polylinePoints
          .map((point) => LatLng(point[0], point[1]))
          .toList();
      _controller.addPolyline(
        NeshanPolyline(
          id: 'route',
          coordinates: points,
          color: AppColors.primaryTeal,
          width: 5,
        ),
      );
    }
  }'''
    source = replace_dart_method(source, '  Future<void> _load() async', replacement)
    source = source.replace('''              if (!isRealDestination)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                  decoration: BoxDecoration(color: AppColors.accentOrange.withOpacity(0.15), borderRadius: BorderRadius.circular(6)),
                  child: Text(strings.sampleBadge, style: const TextStyle(color: AppColors.accentOrange, fontSize: 10)),
                ),''', '', 1)
    source = source.replace('''          Text(
            minutes != null ? '$minutes ${strings.minutesUnit} · $km ${strings.kmUnit}' : strings.calculating,
            style: TextStyle(color: theme.colorScheme.onSurface, fontWeight: FontWeight.bold, fontSize: 15),
          ),''', '''          Text(
            route != null
                ? '$minutes ${strings.minutesUnit} · $km ${strings.kmUnit}'
                : (isRealDestination
                    ? strings.routeUnavailable
                    : strings.destinationMissing),
            style: TextStyle(color: theme.colorScheme.onSurface, fontWeight: FontWeight.bold, fontSize: 15),
          ),''', 1)
    source = source.replace('''              onPressed: onStart,''', '''              onPressed: route == null ? null : onStart,''', 1)
    return source


def patch_app_strings(source: str) -> str:
    if 'String get routeUnavailable =>' not in source:
        anchor = "  String get kmUnit => _t('کیلومتر', 'km');"
        addition = anchor + "\n  String get routeUnavailable => _t('مسیر از سرویس نشان دریافت نشد.', 'Route could not be retrieved from Neshan.');\n  String get destinationMissing => _t('هنوز مقصد معتبری برای نمایش مسیر ثبت نشده است.', 'No valid destination has been recorded yet.');"
        if anchor not in source:
            raise SystemExit('AppStrings map labels anchor not found')
        source = source.replace(anchor, addition, 1)
    return source


def patch_neshan_service(source: str) -> str:
    old = '''      if (points.isEmpty) {
        points.addAll([
          [originLat, originLng],
          [destLat, destLng],
        ]);
      }

      return NeshanRoute(
        distanceMeters: ((leg['distance'] as Map<String, dynamic>?)?['value'] as num?)?.toDouble() ?? 0,
        durationSeconds: ((leg['duration'] as Map<String, dynamic>?)?['value'] as num?)?.toDouble() ?? 0,
        polylinePoints: points,
      );'''
    new = '''      final distanceMeters =
          ((leg['distance'] as Map<String, dynamic>?)?['value'] as num?)?.toDouble();
      final durationSeconds =
          ((leg['duration'] as Map<String, dynamic>?)?['value'] as num?)?.toDouble();
      if (distanceMeters == null || durationSeconds == null ||
          !distanceMeters.isFinite || !durationSeconds.isFinite ||
          distanceMeters <= 0 || durationSeconds <= 0) {
        return null;
      }

      // Never fabricate a straight line when the provider returns no geometry.
      return NeshanRoute(
        distanceMeters: distanceMeters,
        durationSeconds: durationSeconds,
        polylinePoints: points,
      );'''
    if new not in source:
        if old not in source:
            raise SystemExit('Neshan route validation anchor not found')
        source = source.replace(old, new, 1)
    return source


def apply(root: Path) -> None:
    targets = {
        'lib/screens/onboarding_screen.dart': patch_onboarding,
        'lib/screens/map_screen.dart': patch_map_screen,
        'lib/services/neshan_service.dart': patch_neshan_service,
        'lib/utils/app_strings.dart': patch_app_strings,
    }
    for relative, patcher in targets.items():
        path = root / relative
        original = path.read_text(encoding='utf-8')
        updated = patcher(original)
        if updated != original:
            path.write_text(updated, encoding='utf-8')
            print('Patched:', relative)
        else:
            print('Already patched:', relative)


if __name__ == '__main__':
    apply(Path(sys.argv[1] if len(sys.argv) > 1 else '.'))
