from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else '.')

def edit(path, old, new, label):
    file = root / path
    source = file.read_text(encoding='utf-8')
    if old not in source:
        raise SystemExit(f'Patch anchor not found: {label} ({path})')
    file.write_text(source.replace(old, new, 1), encoding='utf-8')
    print(f'Patched {path}: {label}')

# incomeGoalAmount is stored in the unit selected at onboarding (daily,
# weekly, or monthly). Ranking, calendar, and per-day comparisons need a
# daily-normalized amount, regardless of the app's current language.
edit(
    'lib/services/ranking_service.dart',
    '  static double hourlyGoal({required double dailyGoal, required double workHours}) {',
    '''  static double dailyEquivalentGoal({required double amount, required String goalType}) {
    final type = goalType.trim().toLowerCase();
    if (type == 'weekly' || type == 'هفتگی') return amount / 7.0;
    if (type == 'monthly' || type == 'ماهانه') return amount / 30.0;
    return amount;
  }

  static double hourlyGoal({required double dailyGoal, required double workHours}) {''',
    'normalize daily, weekly, and monthly income goals',
)

edit(
    'lib/main.dart',
    'RankingService.hourlyGoal(dailyGoal: profile.incomeGoalAmount, workHours: workHoursForOverlay.toDouble())',
    'RankingService.hourlyGoal(dailyGoal: RankingService.dailyEquivalentGoal(amount: profile.incomeGoalAmount, goalType: profile.incomeGoalType), workHours: workHoursForOverlay.toDouble())',
    'normalize foreground overlay hourly goal',
)
edit(
    'lib/main.dart',
    'RankingService.hourlyGoal(dailyGoal: p.incomeGoalAmount, workHours: workHours.toDouble())',
    'RankingService.hourlyGoal(dailyGoal: RankingService.dailyEquivalentGoal(amount: p.incomeGoalAmount, goalType: p.incomeGoalType), workHours: workHours.toDouble())',
    'normalize background trip-ranking hourly goal',
)
edit(
    'lib/screens/check_in_screen.dart',
    'RankingService.hourlyGoal(dailyGoal: profile.incomeGoalAmount, workHours: workHours.toDouble())',
    'RankingService.hourlyGoal(dailyGoal: RankingService.dailyEquivalentGoal(amount: profile.incomeGoalAmount, goalType: profile.incomeGoalType), workHours: workHours.toDouble())',
    'normalize check-in hourly goal',
)
edit(
    'lib/screens/check_in_screen.dart',
    "final controller = TextEditingController(text: profile.incomeGoalAmount.toInt().toString());",
    "final controller = TextEditingController(text: RankingService.dailyEquivalentGoal(amount: profile.incomeGoalAmount, goalType: profile.incomeGoalType).toInt().toString());",
    'show daily equivalent in daily goal adjustment dialog',
)
edit(
    'lib/screens/settings_screen.dart',
    'RankingService.hourlyGoal(dailyGoal: newValue, workHours: workHours.toDouble())',
    'RankingService.hourlyGoal(dailyGoal: RankingService.dailyEquivalentGoal(amount: newValue, goalType: profile.incomeGoalType), workHours: workHours.toDouble())',
    'normalize settings hourly goal after edit',
)
edit(
    'lib/screens/calendar_screen.dart',
    "import '../services/weather_service.dart';",
    "import '../services/weather_service.dart';\nimport '../services/ranking_service.dart';",
    'import daily goal normalization helper',
)
edit(
    'lib/screens/performance_screen.dart',
    "import '../services/ai_service.dart';",
    "import '../services/ai_service.dart';\nimport '../services/ranking_service.dart';",
    'import daily goal normalization helper',
)
edit(
    'lib/screens/calendar_screen.dart',
    'final dailyGoal = profile?.incomeGoalAmount ?? 0;',
    "final dailyGoal = profile == null ? 0.0 : RankingService.dailyEquivalentGoal(amount: profile.incomeGoalAmount, goalType: profile.incomeGoalType);",
    'normalize calendar daily target',
)
edit(
    'lib/screens/performance_screen.dart',
    'final goal = profile?.incomeGoalAmount ?? 0;',
    "final goal = profile == null ? 0.0 : RankingService.dailyEquivalentGoal(amount: profile.incomeGoalAmount, goalType: profile.incomeGoalType);",
    'compare daily performance against daily equivalent',
)
print('WithMate financial goal-period normalization applied.')

# Accessibility events can arrive more than once while Hive persistence is
# awaiting completion. Move the state machine into a terminal phase before
# the first await so duplicate Neshan readings cannot save duplicate trips.
edit(
    'lib/services/trip_session_service.dart',
    'enum _SessionPhase { idle, offerSeen, originTimingDone, awaitingDestinationReading }',
    'enum _SessionPhase { idle, offerSeen, originTimingDone, awaitingDestinationReading, finishing }',
    'add terminal trip-finishing phase',
)
edit(
    'lib/services/trip_session_service.dart',
    '''  Future<void> _finishSession({required double timeToDestinationMin, double? distanceToDestinationKm}) async {
    if (_fare == null || _timeToOriginMin == null) {''',
    '''  Future<void> _finishSession({required double timeToDestinationMin, double? distanceToDestinationKm}) async {
    if (_phase != _SessionPhase.awaitingDestinationReading) return;
    _phase = _SessionPhase.finishing;
    if (_fare == null || _timeToOriginMin == null) {''',
    'lock trip completion before asynchronous persistence',
)
edit(
    'lib/services/trip_session_service.dart',
    '''    await DatabaseService.addTrip(trip);
    _tripRankedController.add(trip);
    _reset();''',
    '''    try {
      await DatabaseService.addTrip(trip);
      _tripRankedController.add(trip);
    } finally {
      _reset();
    }''',
    'always release trip state after persistence attempt',
)
print('WithMate trip-session idempotency fix applied.')


# Notification taps need real named routes and a deferred route path when
# Android cold-starts the process before Navigator is mounted.
route_source = """import 'package:flutter/widgets.dart';
import 'screens/daily_questions_screen.dart';
import 'screens/check_in_screen.dart';

Map<String, WidgetBuilder> buildWithMateRoutes() => {
  '/dailyQuestions': (_) => const DailyQuestionsScreen(),
  '/checkIn': (_) => const CheckInScreen(),
};
"""
route_file = root / 'lib/app_routes.dart'
route_file.write_text(route_source, encoding='utf-8')
print('Created lib/app_routes.dart with notification destinations.')

edit(
    'lib/main.dart',
    "import 'screens/splash_screen.dart';",
    "import 'screens/splash_screen.dart';\nimport 'app_routes.dart';",
    'import notification route table',
)
edit(
    'lib/main.dart',
    "              navigatorKey: navigatorKey,\n              title: 'WithMate',",
    "              navigatorKey: navigatorKey,\n              routes: buildWithMateRoutes(),\n              title: 'WithMate',",
    'register named notification destinations',
)
edit(
    'lib/main.dart',
    "    WidgetsBinding.instance.addPostFrameCallback((_) {\n      OverlayService.restoreForCurrentShift(",
    "    WidgetsBinding.instance.addPostFrameCallback((_) {\n      NotificationService.instance.navigatePendingNotification();\n      OverlayService.restoreForCurrentShift(",
    'deliver cold-start notification after Navigator mounts',
)

edit(
    'lib/services/notification_service.dart',
    '  bool _initialized = false;',
    '  bool _initialized = false;\n  String? _pendingRoute;',
    'retain notification route until Navigator is ready',
)
edit(
    'lib/services/notification_service.dart',
    "    await _plugin.initialize(initSettings, onDidReceiveNotificationResponse: _onNotificationTapped);",
    "    await _plugin.initialize(initSettings, onDidReceiveNotificationResponse: _onNotificationTapped);\n    final launchDetails = await _plugin.getNotificationAppLaunchDetails();\n    if (launchDetails?.didNotificationLaunchApp == true) {\n      _pendingRoute = launchDetails?.notificationResponse?.payload;\n    }",
    'capture notification cold-start payload',
)
edit(
    'lib/services/notification_service.dart',
    """  void _onNotificationTapped(NotificationResponse response) {
    final route = response.payload;
    if (route == null) return;
    navigatorKey.currentState?.pushNamed(route);
  }""",
    """  void _onNotificationTapped(NotificationResponse response) {
    final route = response.payload;
    if (route == null) return;
    final navigator = navigatorKey.currentState;
    if (navigator == null) {
      _pendingRoute = route;
      return;
    }
    navigator.pushNamed(route);
  }

  void navigatePendingNotification() {
    final route = _pendingRoute;
    if (route == null) return;
    final navigator = navigatorKey.currentState;
    if (navigator == null) return;
    _pendingRoute = null;
    navigator.pushNamed(route);
  }""",
    'queue notification navigation until app is ready',
)

edit(
    'lib/screens/onboarding_screen.dart',
    "import '../services/app_settings_service.dart';",
    "import '../services/app_settings_service.dart';\nimport '../services/notification_service.dart';",
    'import morning reminder scheduler',
)
edit(
    'lib/screens/onboarding_screen.dart',
    "    await box.put('profile', profile);",
    "    await box.put('profile', profile);\n    await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);",
    'schedule the 8am reminder immediately after onboarding',
)

print('WithMate notification routing and onboarding reminder fixes applied.')
