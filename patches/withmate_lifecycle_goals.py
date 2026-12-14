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
    ++_generation;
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
    } finally { _showing = false; _opening = false; }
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

  static DateTime _dateOnly(DateTime value) => DateTime(value.year, value.month, value.day);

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
    return days == 0 ? 0 : remainingAmount / days;
  }

  double get dailyRequiredAmount => dailyRequiredAmountAt(DateTime.now());
""", "daily savings calculations")

edit("lib/screens/financial_goals_screen.dart",
  "                final daysLeft = goal.deadline.difference(DateTime.now()).inDays;",
  """                final now = DateTime.now();
                final daysLeft = goal.daysRemainingInclusiveAt(now);
                final isOverdue = goal.isOverdueAt(now);
                final dailyRequired = goal.dailyRequiredAmountAt(now);""", "inclusive deadline")

old_status = """                            daysLeft >= 0 ? '$daysLeft """ + chr(36) + """{strings.daysLeft}' : strings.deadlinePassed,
                            style: TextStyle(color: daysLeft >= 0 ? onSurface.withOpacity(0.4) : AppColors.errorRed, fontSize: 12),"""
new_status = """                            goal.isComplete ? 'هدف تکمیل شده' : isOverdue ? strings.deadlinePassed : daysLeft.toString() + ' ' + strings.daysLeft,
                            style: TextStyle(color: goal.isComplete ? AppColors.successGreen : isOverdue ? AppColors.errorRed : onSurface.withOpacity(0.4), fontSize: 12),"""
edit("lib/screens/financial_goals_screen.dart", old_status, new_status, "goal status")

edit("lib/screens/financial_goals_screen.dart",
  """                      if (!goal.isComplete) ...[
                        const SizedBox(height: AppSpacing.sm),
                        SizedBox(""",
  """                      const SizedBox(height: AppSpacing.sm),
                      if (goal.isComplete)
                        const Text('هدف تکمیل شده', style: TextStyle(color: AppColors.successGreen, fontWeight: FontWeight.w600))
                      else if (isOverdue)
                        Text('مهلت گذشته — مبلغ باقی‌مانده: ' + goal.remainingAmount.toInt().toString() + ' ' + strings.toman,
                          style: const TextStyle(color: AppColors.errorRed, fontWeight: FontWeight.w600))
                      else
                        Text('پس‌انداز روزانهٔ موردنیاز: ' + dailyRequired.toInt().toString() + ' ' + strings.toman,
                          style: TextStyle(color: AppColors.primaryTeal, fontWeight: FontWeight.w600)),
                      if (!goal.isComplete) ...[
                        const SizedBox(height: AppSpacing.sm),
                        SizedBox(""", "daily savings UI")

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
