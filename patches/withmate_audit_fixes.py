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
    'lib/services/notification_service.dart',
    '  bool _initialized = false;',
    '  bool _initialized = false;\n  String? _pendingRoute;\n  bool _splashComplete = false;',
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
    if (!_splashComplete || navigator == null) {
      _pendingRoute = route;
      return;
    }
    navigator.pushNamed(route);
  }

  bool navigatePendingNotification({bool replaceCurrent = false}) {
    final route = _pendingRoute;
    if (route == null) return false;
    final navigator = navigatorKey.currentState;
    if (navigator == null) return false;
    _pendingRoute = null;
    _splashComplete = true;
    if (replaceCurrent) {
      navigator.pushReplacementNamed(route);
    } else {
      navigator.pushNamed(route);
    }
    return true;
  }

  void markSplashComplete() => _splashComplete = true;""",
    'queue notification navigation until app is ready',
)

edit(
    'lib/screens/splash_screen.dart',
    "import '../services/app_settings_service.dart';",
    "import '../services/app_settings_service.dart';\nimport '../services/notification_service.dart';",
    'import notification navigation for splash completion',
)
edit(
    'lib/screens/splash_screen.dart',
    """    if (!mounted) return;

    final box = Hive.box<UserProfile>(HiveBoxes.userProfile);""",
    """    if (!mounted) return;
    if (NotificationService.instance.navigatePendingNotification(replaceCurrent: true)) return;
    NotificationService.instance.markSplashComplete();

    final box = Hive.box<UserProfile>(HiveBoxes.userProfile);""",
    'honor notification route after splash instead of overwriting it',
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


# Do not invent Tehran as the rider's current weather or geocoding location.
# GPS, an explicit city, or a valid last-known coordinate must exist.
edit(
    'lib/services/location_service.dart',
    """  static Future<GeoPoint> getBestKnownCoordinates() async {
    final position = await getCurrentPosition();
    if (position != null) return GeoPoint(position.latitude, position.longitude);

    final manual = AppSettingsService.manualCityCoords();
    if (manual != null) return manual;

    final lastKnown = AppSettingsService.lastKnownLocation();
    if (lastKnown != null) return lastKnown;

    return const GeoPoint(35.6892, 51.3890); // Tehran
  }""",
    """  static Future<GeoPoint?> getBestKnownCoordinates() async {
    final position = await getCurrentPosition();
    if (position != null) return GeoPoint(position.latitude, position.longitude);

    return AppSettingsService.manualCityCoords() ??
        AppSettingsService.lastKnownLocation();
  }""",
    'remove hard-coded Tehran as a false location',
)
edit(
    'lib/services/weather_service.dart',
    """    final coords = await LocationService.getBestKnownCoordinates();
    return _repository.getWeather(latitude: coords.latitude, longitude: coords.longitude);""",
    """    final coords = await LocationService.getBestKnownCoordinates();
    if (coords == null) {
      return const WeatherResult(
        snapshot: null,
        fromCache: false,
        error: 'Location unavailable; enable GPS or choose a city.',
      );
    }
    return _repository.getWeather(latitude: coords.latitude, longitude: coords.longitude);""",
    'show unavailable weather instead of wrong-city forecast',
)
edit(
    'lib/main.dart',
    """  // Bias point for the search call when this background isolate has no GPS
  // fix of its own (Tehran, purely as a geographic anchor). Swap for a real
  // last-known position if you start persisting one from the main isolate's
  // LocationService.
  const fallbackLat = 35.6892, fallbackLng = 51.3890;

  try {
    final originResults = await NeshanService.search(originText, centerLat: fallbackLat, centerLng: fallbackLng);
    final destResults = await NeshanService.search(destinationText, centerLat: fallbackLat, centerLng: fallbackLng);""",
    """  // Use only an explicitly selected city or a validated last-known point.
  // Without a location, do not bias both geocoding requests toward Tehran.
  final center = AppSettingsService.manualCityCoords() ??
      AppSettingsService.lastKnownLocation();
  if (center == null) return {};

  try {
    final originResults = await NeshanService.search(originText, centerLat: center.latitude, centerLng: center.longitude);
    final destResults = await NeshanService.search(destinationText, centerLat: center.latitude, centerLng: center.longitude);""",
    'use rider location for route geocoding',
)

# Persist the complete forecast, not only current conditions, so the last
# hourly/daily forecast remains available when the rider is offline.
edit(
    'lib/models/weather_models.dart',
    """  Map<String, dynamic> toCacheJson() => {
        'latitude': latitude,
        'longitude': longitude,
        'current': current.toJson(),
        'fetchedAt': fetchedAt.toIso8601String(),
        // Hourly/daily arrays are intentionally left out of the cache
        // payload to keep it small - current conditions are what stays
        // useful after a short offline gap; re-fetch for a stale forecast.
      };

  factory WeatherSnapshot.fromCacheJson(Map<String, dynamic> j) => WeatherSnapshot(
        latitude: (j['latitude'] as num).toDouble(),
        longitude: (j['longitude'] as num).toDouble(),
        current: CurrentWeather.fromJson(j['current'] as Map<String, dynamic>),
        hourly: const [],
        daily: const [],
        fetchedAt: DateTime.parse(j['fetchedAt'] as String),
      );""",
    """  Map<String, dynamic> toCacheJson() => {
        'latitude': latitude,
        'longitude': longitude,
        'current': current.toJson(),
        'hourly': hourly.map((h) => {
          'time': h.time.toIso8601String(),
          'temperature': h.temperature,
          'precipitationProbability': h.precipitationProbability,
          'windSpeed': h.windSpeed,
          'weatherCode': h.weatherCode,
        }).toList(),
        'daily': daily.map((d) => {
          'date': d.date.toIso8601String(),
          'tempMax': d.tempMax,
          'tempMin': d.tempMin,
          'apparentTempMax': d.apparentTempMax,
          'precipitationProbabilityMax': d.precipitationProbabilityMax,
          'rainSum': d.rainSum,
          'snowfallSum': d.snowfallSum,
          'windSpeedMax': d.windSpeedMax,
          'windGustsMax': d.windGustsMax,
          'sunrise': d.sunrise?.toIso8601String(),
          'sunset': d.sunset?.toIso8601String(),
          'uvIndexMax': d.uvIndexMax,
          'weatherCode': d.weatherCode,
        }).toList(),
        'fetchedAt': fetchedAt.toIso8601String(),
      };

  factory WeatherSnapshot.fromCacheJson(Map<String, dynamic> j) {
    final hourly = ((j['hourly'] as List?) ?? const []).map((raw) {
      final h = Map<String, dynamic>.from(raw as Map);
      return HourlyWeatherPoint(
        time: DateTime.parse(h['time'] as String),
        temperature: (h['temperature'] as num).toDouble(),
        precipitationProbability: (h['precipitationProbability'] as num).toDouble(),
        windSpeed: (h['windSpeed'] as num).toDouble(),
        weatherCode: (h['weatherCode'] as num).toInt(),
      );
    }).toList();
    final daily = ((j['daily'] as List?) ?? const []).map((raw) {
      final d = Map<String, dynamic>.from(raw as Map);
      return DailyWeatherPoint(
        date: DateTime.parse(d['date'] as String),
        tempMax: (d['tempMax'] as num).toDouble(),
        tempMin: (d['tempMin'] as num).toDouble(),
        apparentTempMax: (d['apparentTempMax'] as num).toDouble(),
        precipitationProbabilityMax: (d['precipitationProbabilityMax'] as num).toDouble(),
        rainSum: (d['rainSum'] as num).toDouble(),
        snowfallSum: (d['snowfallSum'] as num).toDouble(),
        windSpeedMax: (d['windSpeedMax'] as num).toDouble(),
        windGustsMax: (d['windGustsMax'] as num).toDouble(),
        sunrise: d['sunrise'] == null ? null : DateTime.tryParse(d['sunrise'] as String),
        sunset: d['sunset'] == null ? null : DateTime.tryParse(d['sunset'] as String),
        uvIndexMax: (d['uvIndexMax'] as num?)?.toDouble(),
        weatherCode: (d['weatherCode'] as num).toInt(),
      );
    }).toList();
    return WeatherSnapshot(
      latitude: (j['latitude'] as num).toDouble(),
      longitude: (j['longitude'] as num).toDouble(),
      current: CurrentWeather.fromJson(j['current'] as Map<String, dynamic>),
      hourly: hourly,
      daily: daily,
      fetchedAt: DateTime.parse(j['fetchedAt'] as String),
    );
  }""",
    'cache and restore hourly and daily forecasts',
)

edit(
    'lib/services/weather_repository.dart',
    """  Future<WeatherResult> getWeather({required double latitude, required double longitude}) async {
    final key = _keyFor(latitude, longitude);

    try {
      final snapshot = await _provider.fetch(latitude: latitude, longitude: longitude);
      await _box.put(key, jsonEncode(snapshot.toCacheJson()));
      return WeatherResult(snapshot: snapshot, fromCache: false, error: null);
    } catch (e) {
      final cachedRaw = _box.get(key) as String?;
      if (cachedRaw != null) {
        final cached = WeatherSnapshot.fromCacheJson(jsonDecode(cachedRaw) as Map<String, dynamic>);
        return WeatherResult(snapshot: cached, fromCache: true, error: e.toString());
      }
      return WeatherResult(snapshot: null, fromCache: false, error: e.toString());
    }
  }""",
    """  Future<WeatherResult> getWeather({required double latitude, required double longitude}) async {
    final key = _keyFor(latitude, longitude);
    WeatherSnapshot? cached;
    final cachedRaw = _box.get(key) as String?;
    if (cachedRaw != null) {
      try {
        cached = WeatherSnapshot.fromCacheJson(jsonDecode(cachedRaw) as Map<String, dynamic>);
      } catch (_) {
        await _box.delete(key);
      }
    }

    if (cached != null && isFresh(cached)) {
      return WeatherResult(snapshot: cached, fromCache: true, error: null);
    }

    try {
      final snapshot = await _provider.fetch(latitude: latitude, longitude: longitude);
      await _box.put(key, jsonEncode(snapshot.toCacheJson()));
      return WeatherResult(snapshot: snapshot, fromCache: false, error: null);
    } catch (e) {
      if (cached != null) {
        return WeatherResult(snapshot: cached, fromCache: true, error: e.toString());
      }
      return WeatherResult(snapshot: null, fromCache: false, error: e.toString());
    }
  }""",
    'reuse fresh cache and preserve stale forecast offline',
)
print('WithMate location and weather-cache audit fixes applied.')


# Financial goals need an inclusive calendar-day savings target. Duration.inDays
# against a midnight deadline is time-of-day dependent and can be off by one.
edit(
    'lib/models/user_goal.dart',
    '  bool get isComplete => currentAmount >= targetAmount;',
    """  bool get isComplete => currentAmount >= targetAmount;

  static DateTime _calendarDate(DateTime value) =>
      DateTime(value.year, value.month, value.day);

  bool isOverdueAt(DateTime now) =>
      !isComplete && _calendarDate(deadline).isBefore(_calendarDate(now));

  double dailyRequiredAmountAt(DateTime now) {
    if (isComplete || isOverdueAt(now)) return 0;
    final remaining = (targetAmount - currentAmount).clamp(0, targetAmount);
    final daysInclusive = _calendarDate(deadline)
            .difference(_calendarDate(now))
            .inDays +
        1;
    if (daysInclusive <= 0) return 0;
    return remaining / daysInclusive;
  }""",
    'calculate inclusive daily savings requirement',
)
edit(
    'lib/utils/app_strings.dart',
    "  String get daysLeft => _t('روز مونده', 'days left');\n  String get deadlinePassed => _t('مهلت گذشته', 'Deadline passed');",
    "  String get daysLeft => _t('روز مونده', 'days left');\n  String get deadlinePassed => _t('مهلت گذشته', 'Deadline passed');\n  String get dailyRequiredSavings => _t('پس‌انداز لازم در روز', 'Daily amount needed');\n  String get goalCompleted => _t('هدف تکمیل شد', 'Goal completed');",
    'add daily savings and completed-goal labels',
)
edit(
    'lib/screens/financial_goals_screen.dart',
    '                final daysLeft = goal.deadline.difference(DateTime.now()).inDays;',
    '                final now = DateTime.now();\n                final today = DateTime(now.year, now.month, now.day);\n                final deadlineDay = DateTime(goal.deadline.year, goal.deadline.month, goal.deadline.day);\n                final daysLeft = deadlineDay.difference(today).inDays;',
    'compare deadlines by calendar date, not elapsed hours',
)
edit(
    'lib/screens/financial_goals_screen.dart',
    """                            daysLeft >= 0 ? '$daysLeft \${strings.daysLeft}' : strings.deadlinePassed,
                            style: TextStyle(color: daysLeft >= 0 ? onSurface.withOpacity(0.4) : AppColors.errorRed, fontSize: 12),""",
    """                            goal.isComplete ? strings.goalCompleted : daysLeft >= 0 ? '$daysLeft \${strings.daysLeft}' : strings.deadlinePassed,
                            style: TextStyle(color: goal.isComplete ? AppColors.successGreen : daysLeft >= 0 ? onSurface.withOpacity(0.4) : AppColors.errorRed, fontSize: 12),""",
    'show completed state separately from overdue',
)
edit(
    'lib/screens/financial_goals_screen.dart',
    """                      if (!goal.isComplete) ...[
                        const SizedBox(height: AppSpacing.sm),""",
    """                      if (!goal.isComplete && daysLeft >= 0) ...[
                        const SizedBox(height: AppSpacing.sm),
                        Text(
                          '\${strings.dailyRequiredSavings}: \${goal.dailyRequiredAmountAt(now).toInt()} \${strings.toman}',
                          style: TextStyle(color: onSurface.withOpacity(0.65), fontSize: 12),
                        ),
                      ],
                      if (!goal.isComplete) ...[
                        const SizedBox(height: AppSpacing.sm),""",
    'display daily savings target while deadline is active',
)
print('WithMate financial-goal savings calculation applied.')
