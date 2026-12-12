import 'dart:ui' show DartPluginRegistrant;

import 'package:android_alarm_manager_plus/android_alarm_manager_plus.dart';
import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:hive/hive.dart';
import 'package:hive_flutter/hive_flutter.dart';

import 'weather_alert_service.dart';
import 'weather_service.dart';

class WeatherMorningScheduler {
  WeatherMorningScheduler._();
  static const int alarmId = 80408;

  static Future<bool> initializeAndSchedule({DateTime? now}) async {
    await AndroidAlarmManager.initialize();
    return scheduleNext(now: now);
  }

  static Future<bool> scheduleNext({DateTime? now}) async {
    final current = now ?? DateTime.now();
    var next = DateTime(current.year, current.month, current.day, 8);
    if (!next.isAfter(current)) next = next.add(const Duration(days: 1));
    try {
      final exactScheduled = await AndroidAlarmManager.oneShotAt(
        next, alarmId, withMateWeatherMorningCallback,
        exact: true, allowWhileIdle: true, wakeup: true,
        rescheduleOnReboot: true,
      );
      if (exactScheduled) return true;
    } catch (_) {
      // Android 14+ may deny exact alarms until the user grants special access.
    }
    // Graceful fallback: keep the daily check, accepting OS timing flexibility.
    return AndroidAlarmManager.oneShotAt(
      next, alarmId, withMateWeatherMorningCallback,
      exact: false, allowWhileIdle: true, wakeup: true,
      rescheduleOnReboot: true,
    );
  }
}

@pragma('vm:entry-point')
Future<void> withMateWeatherMorningCallback() async {
  WidgetsFlutterBinding.ensureInitialized();
  DartPluginRegistrant.ensureInitialized();
  try {
    await Hive.initFlutter();
    final settings = await Hive.openBox<dynamic>('appSettings');
    final cache = await Hive.openBox<dynamic>('weatherCacheBox');
    final latitude = _readCoordinate(settings, 'manualCityLat', 'lastLat');
    final longitude = _readCoordinate(settings, 'manualCityLon', 'lastLon');
    await settings.put('weatherLastCheckedAt', DateTime.now().toIso8601String());

    if (latitude != null && longitude != null &&
        settings.get('notif_weather', defaultValue: true) == true) {
      final weather = WeatherService(cache: cache);
      try {
        final forecast = await weather.fetchSixHourForecast(
          latitude: latitude, longitude: longitude, now: DateTime.now(),
        );
        await settings.put('weatherLastForecastAt', forecast.fetchedAt.toIso8601String());
        final isFreshEnough = DateTime.now().difference(forecast.fetchedAt) <= const Duration(hours: 6);
        if (isFreshEnough) {
          final warnings = WeatherAlertService().evaluate(forecast);
          await _notifyOncePerDay(settings, warnings);
        }
      } finally {
        weather.close();
      }
    }
  } catch (_) {
    // The next scheduled check remains the recovery path; never crash the app.
  } finally {
    try {
      await AndroidAlarmManager.initialize();
      await WeatherMorningScheduler.scheduleNext();
    } catch (_) {
      // Startup scheduling retries if the platform temporarily rejects alarms.
    }
  }
}

double? _readCoordinate(Box<dynamic> settings, String preferred, String fallback) {
  final value = settings.get(preferred) ?? settings.get(fallback);
  return value is num ? value.toDouble() : double.tryParse(value?.toString() ?? '');
}

Future<void> _notifyOncePerDay(Box<dynamic> settings, List<WeatherWarning> warnings) async {
  if (warnings.isEmpty) return;
  final grouped = <String, WeatherWarning>{};
  for (final warning in warnings) {
    grouped.putIfAbsent(warning.code, () => warning);
  }
  final plugin = FlutterLocalNotificationsPlugin();
  const initialization = InitializationSettings(
    android: AndroidInitializationSettings('@mipmap/ic_launcher'),
  );
  await plugin.initialize(initialization);
  const details = NotificationDetails(
    android: AndroidNotificationDetails(
      'withmate_weather_alerts',
      'هشدارهای هواشناسی',
      channelDescription: 'هشدار شرایط جوی مؤثر بر فعالیت پیک',
      importance: Importance.high,
      priority: Priority.high,
    ),
  );
  final now = DateTime.now();
  final dayKey = '${now.year}-${now.month}-${now.day}';
  const ids = {'rain': 80481, 'strongWind': 80482, 'cold': 80483, 'heat': 80484, 'dust': 80485};
  const titles = {
    'rain': 'احتمال بارندگی',
    'strongWind': 'هشدار باد شدید',
    'cold': 'هشدار سرمای زیاد',
    'heat': 'هشدار گرمای زیاد',
    'dust': 'هشدار گردوخاک',
  };
  for (final entry in grouped.entries) {
    final key = 'weatherAlert_${dayKey}_${entry.key}';
    if (settings.get(key) == true) continue;
    final hour = entry.value.hour.hour.toString().padLeft(2, '0');
    await plugin.show(
      ids[entry.key]!,
      titles[entry.key]!,
      'برای ساعت $hour شرایط نامساعد پیش‌بینی شده؛ قبل از ادامه مسیر وضعیت را بررسی کن.',
      details,
    );
    await settings.put(key, true);
  }
}
