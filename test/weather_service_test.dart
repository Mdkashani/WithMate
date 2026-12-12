import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:withmate/services/weather_service.dart';

void main() {
  late Directory directory;
  late Box<dynamic> cache;

  setUp(() async {
    directory = await Directory.systemTemp.createTemp('withmate_weather_');
    Hive.init(directory.path);
    cache = await Hive.openBox<dynamic>('weatherCacheBox');
  });

  tearDown(() async {
    await Hive.close();
    await directory.delete(recursive: true);
  });

  test('loads hourly temperature and air-quality fields for six hours', () async {
    var requests = 0;
    final now = DateTime(2026, 3, 21, 8);
    final times = List.generate(7, (i) => DateTime(2026, 3, 21, 8 + i).toIso8601String());
    final client = MockClient((request) async {
      requests++;
      if (request.url.host == 'api.open-meteo.com') {
        return http.Response(jsonEncode({'hourly': {
          'time': times,
          'temperature_2m': [10,11,12,13,14,15,16],
          'precipitation_probability': [0,0,20,60,70,0,0],
          'precipitation': [0,0,0,0.2,0.4,0,0],
          'wind_speed_10m': [5,6,7,8,9,10,11],
          'wind_gusts_10m': [8,9,10,11,12,13,14],
        }}), 200);
      }
      return http.Response(jsonEncode({'hourly': {
        'time': times, 'pm10': [10,11,12,13,14,15,16],
        'pm2_5': [2,3,4,5,6,7,8], 'dust': [0,0,0,1,1,0,0],
        'us_aqi_pm10': [50,70,80,101,110,60,30],
      }}), 200);
    });
    final service = WeatherService(cache: cache, client: client);
    final forecast = await service.fetchSixHourForecast(
      latitude: 35.7, longitude: 51.4, now: now,
    );
    expect(forecast.hours, hasLength(7));
    expect(forecast.hours.first.temperatureC, 10);
    expect(forecast.hours[3].pm10, 13);
    expect(forecast.hours[3].pm10Aqi, 101);
    expect(forecast.isCached, isFalse);
    final cached = await service.fetchSixHourForecast(
      latitude: 35.7, longitude: 51.4, now: now.add(const Duration(minutes: 5)),
    );
    expect(cached.isCached, isTrue);
    expect(requests, 2);
    service.close();
  });

  test('still returns core forecast when air-quality service fails', () async {
    final now = DateTime(2026, 3, 21, 8);
    final times = List.generate(7, (i) => DateTime(2026, 3, 21, 8 + i).toIso8601String());
    final client = MockClient((request) async {
      if (request.url.host == 'air-quality-api.open-meteo.com') {
        return http.Response('unavailable', 503);
      }
      return http.Response(jsonEncode({'hourly': {
        'time': times,
        'temperature_2m': List.filled(7, 18),
        'precipitation_probability': List.filled(7, 0),
        'precipitation': List.filled(7, 0),
        'wind_speed_10m': List.filled(7, 4),
        'wind_gusts_10m': List.filled(7, 8),
      }}), 200);
    });
    final service = WeatherService(cache: cache, client: client);
    final forecast = await service.fetchSixHourForecast(
      latitude: 35.7, longitude: 51.4, now: now,
    );
    expect(forecast.hours, hasLength(7));
    expect(forecast.hours.first.temperatureC, 18);
    expect(forecast.hours.first.dust, isNull);
    service.close();
  });
}
