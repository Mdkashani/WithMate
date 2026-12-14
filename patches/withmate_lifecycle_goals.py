from pathlib import Path
import sys
root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

def edit(path, old, new, label):
    f = root / path
    s = f.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Patch anchor not found: " + label + " (" + path + ")")
    f.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("Patched " + path + ": " + label)

overlay = r"""import 'package:flutter/widgets.dart';
import 'package:flutter_overlay_window/flutter_overlay_window.dart';
import '../utils/app_strings.dart';
import 'ai_service.dart';
import 'app_settings_service.dart';

/// Keep the full-screen order-analysis overlay out of WithMate itself.
class OverlayService {
  OverlayService._();
  static bool _showing = false;
  static bool _opening = false;
  static bool _shiftEligible = false;
  static bool _permissionGranted = false;
  static int _generation = 0;
  static AppLifecycleState _lifecycle = AppLifecycleState.resumed;

  @visibleForTesting
  static bool shouldDisplay({required bool shiftActive, required bool shiftPaused,
    required AppLifecycleState lifecycle}) =>
      shiftActive && !shiftPaused && lifecycle == AppLifecycleState.paused;

  /// Request permission in the foreground; show the overlay only in background.
  static Future<void> start() async {
    _shiftEligible = true;
    final generation = ++_generation;
    try {
      var granted = await FlutterOverlayWindow.isPermissionGranted();
      if (!granted) granted = await FlutterOverlayWindow.requestPermission() == true;
      if (generation != _generation || !_shiftEligible) return;
      _permissionGranted = granted;
      if (granted) await _syncOverlay();
    } catch (_) { _permissionGranted = false; }
  }

  /// Restore an existing shift without prompting during app startup.
  static Future<void> restoreForCurrentShift({required bool active, required bool paused}) async {
    _shiftEligible = active && !paused;
    final generation = ++_generation;
    if (!_shiftEligible) { await _closeOverlay(); return; }
    try {
      _permissionGranted = await FlutterOverlayWindow.isPermissionGranted();
      if (generation == _generation && _permissionGranted) await _syncOverlay();
    } catch (_) { _permissionGranted = false; }
  }

  static Future<void> onAppLifecycleChanged(AppLifecycleState state) async {
    _lifecycle = state;
    if (state == AppLifecycleState.resumed) {
      await _closeOverlay();
    } else if (state == AppLifecycleState.paused && _shiftEligible && _permissionGranted) {
      await _syncOverlay();
    }
  }

  static Future<void> _syncOverlay() async {
    if (!shouldDisplay(shiftActive: _shiftEligible, shiftPaused: false, lifecycle: _lifecycle)
        || !_permissionGranted) { await _closeOverlay(); return; }
    if (_showing || _opening) return;
    _opening = true;
    final t = AppStrings(AppSettingsService.locale.value);
    try {
      await FlutterOverlayWindow.showOverlay(
        overlayTitle: t.overlayServiceNotifTitle,
        overlayContent: t.overlayServiceNotifContent,
        alignment: OverlayAlignment.topRight,
        flag: OverlayFlag.defaultFlag,
        enableDrag: true,
      );
      _opening = false;
      _showing = true;
      // End Shift or returning to WithMate may happen while showOverlay awaits.
      if (!shouldDisplay(shiftActive: _shiftEligible, shiftPaused: false, lifecycle: _lifecycle)) {
        await _closeOverlay(); return;
      }
      await FlutterOverlayWindow.shareData({'type': 'locale', 'code': AppSettingsService.locale.value.languageCode});
      final insights = AiService.current();
      await FlutterOverlayWindow.shareData({
        'type': 'aiInsights', 'isActive': insights.isActive,
        'bestHour': insights.bestHour, 'bestArea': insights.bestArea,
      });
    } catch (_) { _opening = false; _showing = false; }
  }

  static Future<void> _closeOverlay() async {
    // Native overlay state can outlive this isolate's in-memory flag.
    try { await FlutterOverlayWindow.closeOverlay(); } catch (_) {
      // Already closed or platform service unavailable.
    } finally { _showing = false; }
  }

  /// Invalidate pending work so a late Future cannot resurrect the overlay.
  static Future<void> stop() async {
    _shiftEligible = false;
    _permissionGranted = false;
    ++_generation;
    await _closeOverlay();
  }
}
"""
(root / "lib/services/overlay_service.dart").write_text(overlay, encoding="utf-8")

edit("lib/main.dart", "import 'services/notification_service.dart';",
  "import 'services/notification_service.dart';\nimport 'services/overlay_service.dart';", "overlay service import")

old_app = """class WithMateApp extends StatelessWidget {
  const WithMateApp({super.key});
  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<ThemeMode>(
      valueListenable: AppSettingsService.themeMode,
      builder: (context, mode, _) {
        return ValueListenableBuilder<Locale>(
          valueListenable: AppSettingsService.locale,
          builder: (context, locale, _) {
            return MaterialApp(
              navigatorKey: navigatorKey,
              title: 'WithMate',
              debugShowCheckedModeBanner: false,
              localizationsDelegates: const [
                GlobalMaterialLocalizations.delegate,
                GlobalWidgetsLocalizations.delegate,
                GlobalCupertinoLocalizations.delegate,
              ],
              supportedLocales: const [Locale('fa', 'IR'), Locale('en', 'US')],
              locale: locale,
              themeMode: mode,
              theme: AppThemes.light,
              darkTheme: AppThemes.dark,
              home: const SplashScreen(),
            );
          },
        );
      },
    );
  }
}
"""
new_app = """class WithMateApp extends StatefulWidget {
  const WithMateApp({super.key});
  @override
  State<WithMateApp> createState() => _WithMateAppState();
}

class _WithMateAppState extends State<WithMateApp> with WidgetsBindingObserver {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      OverlayService.restoreForCurrentShift(
        active: AppSettingsService.isShiftActive,
        paused: AppSettingsService.isShiftPaused,
      );
    });
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    OverlayService.onAppLifecycleChanged(state);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<ThemeMode>(
      valueListenable: AppSettingsService.themeMode,
      builder: (context, mode, _) {
        return ValueListenableBuilder<Locale>(
          valueListenable: AppSettingsService.locale,
          builder: (context, locale, _) {
            return MaterialApp(
              navigatorKey: navigatorKey,
              title: 'WithMate',
              debugShowCheckedModeBanner: false,
              localizationsDelegates: const [
                GlobalMaterialLocalizations.delegate,
                GlobalWidgetsLocalizations.delegate,
                GlobalCupertinoLocalizations.delegate,
              ],
              supportedLocales: const [Locale('fa', 'IR'), Locale('en', 'US')],
              locale: locale,
              themeMode: mode,
              theme: AppThemes.light,
              darkTheme: AppThemes.dark,
              home: const SplashScreen(),
            );
          },
        );
      },
    );
  }
}
"""
edit("lib/main.dart", old_app, new_app, "lifecycle observer and shift restore")

edit("lib/models/user_goal.dart",
  "  double get progressRatio => targetAmount <= 0 ? 0 : (currentAmount / targetAmount).clamp(0, 1);\n  bool get isComplete => currentAmount >= targetAmount;\n",
  """  double get progressRatio => targetAmount <= 0 ? 0 : (currentAmount / targetAmount).clamp(0, 1);
  bool get isComplete => currentAmount >= targetAmount;

  double get remainingAmount {
    final value = targetAmount - currentAmount;
    return value > 0 ? value : 0;
  }

  static DateTime _dateOnly(DateTime value) => DateTime.utc(value.year, value.month, value.day);

  /// Counts today and the deadline day as available saving days.
  int daysRemainingInclusiveAt(DateTime now) {
    final days = _dateOnly(deadline).difference(_dateOnly(now)).inDays;
    return days < 0 ? 0 : days + 1;
  }

  bool isOverdueAt(DateTime now) => !isComplete && _dateOnly(deadline).isBefore(_dateOnly(now));

  /// Completed and overdue goals have no actionable daily target.
  double dailyRequiredAmountAt(DateTime now) {
    if (isComplete || isOverdueAt(now)) return 0;
    final days = daysRemainingInclusiveAt(now);
    return days == 0 ? 0 : (remainingAmount / days).ceilToDouble();
  }

  double get dailyRequiredAmount => dailyRequiredAmountAt(DateTime.now());
""", "daily savings calculations")

edit("lib/utils/app_strings.dart",
  "  String get deadlinePassed => _t('مهلت گذشته', 'Deadline passed');",
  """  String get deadlinePassed => _t('مهلت گذشته', 'Deadline passed');
  String get dailySavingsRequired => _t('پس‌انداز روزانهٔ موردنیاز', 'Daily savings needed');
  String get remainingAmount => _t('مبلغ باقی‌مانده', 'Remaining amount');
  String get goalCompleted => _t('هدف تکمیل شده', 'Goal completed');""",
  "goal labels")

edit("lib/screens/financial_goals_screen.dart",
  "                final daysLeft = goal.deadline.difference(DateTime.now()).inDays;",
  """                final now = DateTime.now();
                final daysLeft = goal.daysRemainingInclusiveAt(now);
                final isOverdue = goal.isOverdueAt(now);
                final dailyRequired = goal.dailyRequiredAmountAt(now);""", "inclusive deadline")

old_status = """                            daysLeft >= 0 ? '$daysLeft """ + chr(36) + """{strings.daysLeft}' : strings.deadlinePassed,
                            style: TextStyle(color: daysLeft >= 0 ? onSurface.withOpacity(0.4) : AppColors.errorRed, fontSize: 12),"""
new_status = """                            goal.isComplete ? strings.goalCompleted : isOverdue ? strings.deadlinePassed : daysLeft.toString() + ' ' + strings.daysLeft,
                            style: TextStyle(color: goal.isComplete ? AppColors.successGreen : isOverdue ? AppColors.errorRed : onSurface.withOpacity(0.4), fontSize: 12),"""
edit("lib/screens/financial_goals_screen.dart", old_status, new_status, "goal status")

edit("lib/screens/financial_goals_screen.dart",
  """                      if (!goal.isComplete) ...[
                        const SizedBox(height: AppSpacing.sm),
                        SizedBox(""",
  """                      const SizedBox(height: AppSpacing.sm),
                      if (!goal.isComplete && isOverdue)
                        Text(strings.deadlinePassed + ' — ' + strings.remainingAmount + ': ' + goal.remainingAmount.toInt().toString() + ' ' + strings.toman,
                          style: const TextStyle(color: AppColors.errorRed, fontWeight: FontWeight.w600))
                      else if (!goal.isComplete)
                        Text(strings.dailySavingsRequired + ': ' + dailyRequired.toInt().toString() + ' ' + strings.toman,
                          style: TextStyle(color: AppColors.primaryTeal, fontWeight: FontWeight.w600)),
                      if (!goal.isComplete) ...[
                        const SizedBox(height: AppSpacing.sm),
                        SizedBox(""", "daily savings UI")

# Restore Neshan markers with its current "position" API and provide explicit GPS recentering.
map_file = root / "lib/screens/map_screen.dart"
map_source = map_file.read_text(encoding="utf-8")
map_source = map_source.replace("`latLng:`", "`position:`")
map_source = map_source.replace("NeshanMarker(id: 'origin', latLng: _origin!)", "NeshanMarker(id: 'origin', position: _origin!, title: 'موقعیت من', color: AppColors.primaryTeal)")
map_source = map_source.replace("NeshanMarker(id: 'destination', latLng: _destination!)", "NeshanMarker(id: 'destination', position: _destination!, title: 'مقصد سفارش', color: AppColors.accentOrange)")
map_source = map_source.replace("  bool _usingRealDestination = false;\n", "  bool _usingRealDestination = false;\n  bool _originIsLive = false;\n  bool _refreshingLocation = false;\n")
map_source = map_source.replace("_tripSub = AppSettingsService.watchCurrentTrip().listen((_) => _load());", "_tripSub = AppSettingsService.watchCurrentTrip().listen((_) => _load(requestGps: false, showLoading: false));")
map_source = map_source.replace("    _tripSub?.cancel();\n    super.dispose();", "    _tripSub?.cancel();\n    _controller.dispose();\n    super.dispose();")
map_source = map_source.replace("              initialZoom: 13,\n            ),", "              initialZoom: 13,\n              showCurrentLocationButton: false,\n            ),")
old_load = """  Future<void> _load() async {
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
  }
"""
new_load = """  Future<void> _load({bool requestGps = true, bool showFeedback = false, bool showLoading = true}) async {
    if (showLoading && mounted) setState(() => _loading = true);
    LatLng? origin = _origin;
    var originIsLive = _originIsLive;

    if (requestGps) {
      try {
        final position = await LocationService.getCurrentPosition();
        if (position != null) {
          origin = LatLng(position.latitude, position.longitude);
          originIsLive = true;
        } else {
          originIsLive = false;
        }
      } catch (_) {
        originIsLive = false;
      }
    }

    // Use an explicitly saved city or last-known point; never fake Tehran as live GPS.
    if (origin == null) {
      final saved = AppSettingsService.manualCityCoords() ?? AppSettingsService.lastKnownLocation();
      if (saved != null) origin = LatLng(saved.latitude, saved.longitude);
    }

    final realDest = AppSettingsService.currentTripDestination();
    final destination = realDest == null ? null : LatLng(realDest.latitude, realDest.longitude);
    NeshanRoute? route;
    if (origin != null && destination != null) {
      route = await NeshanService.getRoute(
        originLat: origin.latitude, originLng: origin.longitude,
        destLat: destination.latitude, destLng: destination.longitude,
      );
    }

    if (!mounted) return;
    setState(() {
      _origin = origin;
      _originIsLive = originIsLive;
      _destination = destination;
      _destinationText = realDest == null ? null : AppSettingsService.currentTripDestinationText();
      _usingRealDestination = realDest != null;
      _route = route;
      _loading = false;
    });

    try {
      await _controller.ready;
      if (!mounted) return;
      if (origin != null) _controller.moveToLocation(origin.latitude, origin.longitude, zoom: 14);
      _controller.updateMarkers(_mapMarkers);
      final points = route?.polylinePoints.map((p) => LatLng(p[0], p[1])).toList() ?? <LatLng>[];
      _controller.updatePolylines(points.isEmpty
          ? <NeshanPolyline>[]
          : [NeshanPolyline(id: 'route', coordinates: points, color: AppColors.primaryTeal, width: 5)]);
    } catch (_) {
      // The map may still be initializing; its next rebuild receives markers.
    }

    if (showFeedback && mounted) {
      final strings = AppStrings.of(context);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(originIsLive ? strings.mapLocationUpdated : strings.mapLocationPermissionError)),
      );
    }
  }

  List<NeshanMarker> get _mapMarkers {
    final markers = <NeshanMarker>[];
    if (_origin != null) {
      markers.add(NeshanMarker(id: 'origin', position: _origin!,
        title: _originIsLive ? 'موقعیت زنده من' : 'موقعیت ذخیره‌شده',
        color: AppColors.primaryTeal));
    }
    if (_destination != null) {
      markers.add(NeshanMarker(id: 'destination', position: _destination!,
        title: 'مقصد سفارش', color: AppColors.accentOrange));
    }
    return markers;
  }

  Future<void> _refreshLocation() async {
    if (_refreshingLocation) return;
    setState(() => _refreshingLocation = true);
    try {
      await _load(requestGps: true, showFeedback: true, showLoading: false);
    } finally {
      if (mounted) setState(() => _refreshingLocation = false);
    }
  }
"""
if old_load not in map_source: raise SystemExit("Map _load anchor not found")
map_source = map_source.replace(old_load, new_load, 1)
map_source = map_source.replace("""markers: [
              if (_origin != null) NeshanMarker(id: 'origin', position: _origin!, title: 'موقعیت من', color: AppColors.primaryTeal),
              if (_destination != null) NeshanMarker(id: 'destination', position: _destination!, title: 'مقصد سفارش', color: AppColors.accentOrange),
            ],""", "markers: _mapMarkers,")
map_source = map_source.replace("""          if (_loading) const Positioned.fill(child: Center(child: CircularProgressIndicator(color: AppColors.primaryTeal))),
          Positioned(
            left: AppSpacing.md,""", """          if (_loading) const Positioned.fill(child: Center(child: CircularProgressIndicator(color: AppColors.primaryTeal))),
          Positioned(
            top: AppSpacing.md,
            right: AppSpacing.md,
            child: FloatingActionButton.small(
              heroTag: 'withmate-map-my-location',
              onPressed: _refreshingLocation ? null : _refreshLocation,
              backgroundColor: Theme.of(context).colorScheme.surface,
              child: _refreshingLocation
                  ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.primaryTeal))
                  : const Icon(Icons.my_location, color: AppColors.primaryTeal),
            ),
          ),
          if (!_originIsLive)
            Positioned(
              top: AppSpacing.md,
              left: AppSpacing.md,
              right: 76,
              child: Material(
                color: Theme.of(context).colorScheme.surface.withOpacity(0.92),
                borderRadius: BorderRadius.circular(10),
                child: Padding(
                  padding: const EdgeInsets.all(AppSpacing.sm),
                  child: Text(_origin == null ? AppStrings.of(context).mapLocationPermissionError : AppStrings.of(context).mapUsingSavedLocation,
                    style: TextStyle(color: Theme.of(context).colorScheme.onSurface, fontSize: 11)),
                ),
              ),
            ),
          Positioned(
            left: AppSpacing.md,""")
old_route = "minutes != null ? '$minutes " + chr(36) + "{strings.minutesUnit} · $km " + chr(36) + "{strings.kmUnit}' : strings.calculating,"
map_source = map_source.replace(old_route, "minutes != null ? '$minutes " + chr(36) + "{strings.minutesUnit} · $km " + chr(36) + "{strings.kmUnit}' : strings.mapRouteUnavailable,")
map_file.write_text(map_source, encoding="utf-8")
print("Patched lib/screens/map_screen.dart: live GPS recenter, truthful fallback, markers and route refresh")

edit("lib/utils/app_strings.dart",
  "  String get calculating => _t('در حال محاسبه...', 'Calculating...');",
  """  String get calculating => _t('در حال محاسبه...', 'Calculating...');
  String get mapLocationUpdated => _t('موقعیت به‌روز شد.', 'Location updated.');
  String get mapLocationPermissionError => _t('موقعیت دریافت نشد؛ GPS و مجوز مکان را بررسی کن.', 'Could not get location. Check GPS and location permission.');
  String get mapUsingSavedLocation => _t('موقعیت ذخیره‌شده نمایش داده می‌شود؛ GPS زنده نیست.', 'Showing saved location; live GPS is unavailable.');
  String get mapRouteUnavailable => _t('مسیر فعلاً در دسترس نیست؛ مقصد سفارش یا پاسخ سرویس مسیر موجود نیست.', 'Route unavailable; no order destination or routing response.');""",
  "map status messages")

edit("test/widget_test.dart",
  "      await tester.pump();\n\n      expect(tester.takeException(), isNull);",
  "      await tester.pump();\n      for (var i = 0; i < 8; i++) { await tester.pump(const Duration(milliseconds: 600)); }\n      await tester.pumpAndSettle();\n\n      expect(tester.takeException(), isNull);",
  "let the existing 7-step splash animation finish in the widget smoke test")

test_dir = root / "test"
test_dir.mkdir(parents=True, exist_ok=True)
(test_dir / "user_goal_test.dart").write_text("""import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/models/user_goal.dart';

void main() {
  group('UserGoal daily savings calculation', () {
    test('spreads remaining amount across inclusive calendar days', () {
      final goal = UserGoal(id: 'g1', title: 'هدف', targetAmount: 300000,
        currentAmount: 60000, deadline: DateTime(2026, 12, 16));
      expect(goal.daysRemainingInclusiveAt(DateTime(2026, 12, 14)), 3);
      expect(goal.dailyRequiredAmountAt(DateTime(2026, 12, 14)), 80000);
    });
    test('deadline today means full remaining amount is due today', () {
      final goal = UserGoal(id: 'g2', title: 'هدف', targetAmount: 100000,
        currentAmount: 25000, deadline: DateTime(2026, 12, 14));
      expect(goal.daysRemainingInclusiveAt(DateTime(2026, 12, 14)), 1);
      expect(goal.dailyRequiredAmountAt(DateTime(2026, 12, 14)), 75000);
    });
    test('rounds up fractional daily savings to guarantee the target', () {
      final goal = UserGoal(id: 'g5', title: 'گرد کردن', targetAmount: 100000,
        currentAmount: 0, deadline: DateTime(2026, 12, 16));
      expect(goal.dailyRequiredAmountAt(DateTime(2026, 12, 14)), 33334);
    });
    test('completed and overdue goals require no daily savings', () {
      final complete = UserGoal(id: 'g3', title: 'تکمیل', targetAmount: 100000,
        currentAmount: 100000, deadline: DateTime(2026, 12, 16));
      final overdue = UserGoal(id: 'g4', title: 'عقب‌افتاده', targetAmount: 100000,
        currentAmount: 25000, deadline: DateTime(2026, 12, 13));
      expect(complete.dailyRequiredAmountAt(DateTime(2026, 12, 14)), 0);
      expect(overdue.isOverdueAt(DateTime(2026, 12, 14)), isTrue);
      expect(overdue.dailyRequiredAmountAt(DateTime(2026, 12, 14)), 0);
    });
  });
}
""", encoding="utf-8")

(test_dir / "overlay_service_test.dart").write_text("""import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/overlay_service.dart';

void main() {
  group('OverlayService display policy', () {
    test('does not cover WithMate while foregrounded', () {
      expect(OverlayService.shouldDisplay(shiftActive: true, shiftPaused: false,
        lifecycle: AppLifecycleState.resumed), isFalse);
    });
    test('shows only for active unpaused shift in background', () {
      expect(OverlayService.shouldDisplay(shiftActive: true, shiftPaused: false,
        lifecycle: AppLifecycleState.paused), isTrue);
    });
    test('does not show when paused or ended', () {
      expect(OverlayService.shouldDisplay(shiftActive: true, shiftPaused: true,
        lifecycle: AppLifecycleState.paused), isFalse);
      expect(OverlayService.shouldDisplay(shiftActive: false, shiftPaused: false,
        lifecycle: AppLifecycleState.paused), isFalse);
    });
  });
}
""", encoding="utf-8")
print("WithMate lifecycle and financial-goal patches applied.")
