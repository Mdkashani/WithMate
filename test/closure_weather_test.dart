import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:withmate/models/calendar_event.dart';
import 'package:withmate/models/model_adapters.dart';
import 'package:withmate/services/calendar_closure_service.dart';
import 'package:withmate/services/weather_alert_service.dart';
import 'package:withmate/services/weather_service.dart';

void main() {
  late Directory directory;
  late Box<dynamic> box;
  late CalendarClosureService closures;

  setUp(() async {
    directory = await Directory.systemTemp.createTemp('withmate_closures_');
    Hive.init(directory.path);
    registerWithMateAdapters();
    box = await Hive.openBox<dynamic>('calendar_test');
    closures = CalendarClosureService(box);
  });

  tearDown(() async {
    await Hive.close();
    await directory.delete(recursive: true);
  });

  test('unverified news lead never appears as confirmed closure', () async {
    final event = CalendarEvent(
      date: DateTime(2026, 12, 20), type: 'emergency_closure',
      impact: 'closure', source: 'News report', scope: ClosureScope.city, region: 'Tehran', sourceType: 'official',
    );
    await closures.saveNewsLead(event);
    expect(closures.closuresOn(DateTime(2026, 12, 20), city: 'Tehran'), isEmpty);
    expect(event.changeHistory, hasLength(1));
    event.source = 'Tehran Governor Office';
    event.sourceType = 'official';
    await closures.updateStatus(event, ClosureStatus.confirmedOfficial,
        verifiedAt: DateTime(2026, 12, 19, 19));
    expect(closures.closuresOn(DateTime(2026, 12, 20), city: 'Tehran'), hasLength(1));
    expect(event.changeHistory, hasLength(2));
  });

  test('confirmed closure requires source and verification timestamp', () async {
    final event = CalendarEvent(
      date: DateTime(2026, 12, 20), type: 'city_closure', impact: 'closure',
      source: 'Governor office', scope: ClosureScope.city, region: 'Tehran',
      sourceType: 'official', status: ClosureStatus.confirmedOfficial,
    );
    await expectLater(closures.save(event), throwsArgumentError);
    event.verifiedAt = DateTime(2026, 12, 19, 18);
    await closures.save(event);
    expect(closures.closuresOn(DateTime(2026, 12, 20), city: 'Tehran'), hasLength(1));
    expect(closures.closuresOn(DateTime(2026, 12, 20), city: 'Karaj'), isEmpty);
  });

  test('weather alerts distinguish rain, wind, cold and dust', () {
    final time = DateTime(2026, 12, 12, 9);
    final forecast = WeatherForecast(
      latitude: 35.7, longitude: 51.4, fetchedAt: time,
      isCached: false,
      hours: [WeatherHour(
        time: time, temperatureC: 1, precipitationProbability: 80,
        precipitationMm: 0.4, windSpeedKmh: 32, windGustKmh: 45,
        dust: 120,
      )],
    );
    final alerts = const WeatherAlertService(
      thresholds: WeatherAlertThresholds(dustUgM3: 100),
    ).evaluate(forecast);
    expect(alerts.map((alert) => alert.code), containsAll(['rain', 'strongWind', 'cold', 'dust']));
  });
}
