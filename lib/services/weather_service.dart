import 'dart:convert';

import 'package:hive/hive.dart';
import 'package:http/http.dart' as http;

class WeatherHour {
  const WeatherHour({
    required this.time,
    required this.temperatureC,
    required this.precipitationProbability,
    required this.precipitationMm,
    required this.windSpeedKmh,
    required this.windGustKmh,
    this.pm10,
    this.pm25,
    this.dust,
    this.pm10Aqi,
  });

  final DateTime time;
  final double? temperatureC;
  final int? precipitationProbability;
  final double? precipitationMm;
  final double? windSpeedKmh;
  final double? windGustKmh;
  final double? pm10;
  final double? pm25;
  final double? dust;
  final int? pm10Aqi;

  Map<String, dynamic> toJson() => {
    'time': time.toIso8601String(),
    'temperatureC': temperatureC,
    'precipitationProbability': precipitationProbability,
    'precipitationMm': precipitationMm,
    'windSpeedKmh': windSpeedKmh,
    'windGustKmh': windGustKmh,
    'pm10': pm10,
    'pm25': pm25,
    'dust': dust,
    'pm10Aqi': pm10Aqi,
  };

  factory WeatherHour.fromJson(Map<dynamic, dynamic> json) => WeatherHour(
    time: DateTime.parse(json['time'] as String),
    temperatureC: (json['temperatureC'] as num?)?.toDouble(),
    precipitationProbability: (json['precipitationProbability'] as num?)?.toInt(),
    precipitationMm: (json['precipitationMm'] as num?)?.toDouble(),
    windSpeedKmh: (json['windSpeedKmh'] as num?)?.toDouble(),
    windGustKmh: (json['windGustKmh'] as num?)?.toDouble(),
    pm10: (json['pm10'] as num?)?.toDouble(),
    pm25: (json['pm25'] as num?)?.toDouble(),
    dust: (json['dust'] as num?)?.toDouble(),
    pm10Aqi: (json['pm10Aqi'] as num?)?.toInt(),
  );
}

class WeatherForecast {
  const WeatherForecast({
    required this.latitude,
    required this.longitude,
    required this.fetchedAt,
    required this.hours,
    required this.isCached,
  });

  final double latitude;
  final double longitude;
  final DateTime fetchedAt;
  final List<WeatherHour> hours;
  final bool isCached;

  Map<String, dynamic> toJson() => {
    'latitude': latitude,
    'longitude': longitude,
    'fetchedAt': fetchedAt.toIso8601String(),
    'hours': hours.map((hour) => hour.toJson()).toList(),
  };

  factory WeatherForecast.fromJson(Map<dynamic, dynamic> json, {bool isCached = true}) =>
      WeatherForecast(
        latitude: (json['latitude'] as num).toDouble(),
        longitude: (json['longitude'] as num).toDouble(),
        fetchedAt: DateTime.parse(json['fetchedAt'] as String),
        hours: (json['hours'] as List)
            .map((item) => WeatherHour.fromJson(item as Map))
            .toList(growable: false),
        isCached: isCached,
      );
}

/// Open-Meteo hourly forecast client. Notification scheduling and alert
/// delivery belong to NotificationService; this class only fetches and caches
/// source data so forecast values are never presented as observed facts.
class WeatherService {
  WeatherService({
    required Box<dynamic> cache,
    http.Client? client,
    this.cacheTtl = const Duration(minutes: 30),
  }) : _cache = cache, _client = client ?? http.Client();

  final Box<dynamic> _cache;
  final http.Client _client;
  final Duration cacheTtl;

  void close() => _client.close();

  Future<WeatherForecast> fetchSixHourForecast({
    required double latitude,
    required double longitude,
    DateTime? now,
  }) async {
    final current = now ?? DateTime.now();
    final key = 'weather_${latitude.toStringAsFixed(2)}_${longitude.toStringAsFixed(2)}';
    final cachedRaw = _cache.get(key);
    WeatherForecast? cached;
    if (cachedRaw is Map) {
      try { cached = WeatherForecast.fromJson(cachedRaw); } catch (_) { cached = null; }
    }
    if (cached != null && current.difference(cached.fetchedAt) <= cacheTtl &&
        cached.hours.isNotEmpty) {
      final remaining = _nextSixHours(cached.hours, current);
      if (remaining.isNotEmpty) {
        return WeatherForecast(
          latitude: cached.latitude, longitude: cached.longitude,
          fetchedAt: cached.fetchedAt, hours: remaining, isCached: true,
        );
      }
    }

    try {
      final weatherUri = Uri.https('api.open-meteo.com', '/v1/forecast', {
        'latitude': latitude.toString(),
        'longitude': longitude.toString(),
        'hourly': 'temperature_2m,precipitation_probability,precipitation,wind_speed_10m,wind_gusts_10m',
        'forecast_days': '2',
        'timezone': 'auto',
      });
      final airUri = Uri.https('air-quality-api.open-meteo.com', '/v1/air-quality', {
        'latitude': latitude.toString(),
        'longitude': longitude.toString(),
        'hourly': 'pm10,pm2_5,dust,us_aqi_pm10',
        'forecast_days': '2',
        'timezone': 'auto',
      });
      final weatherResponse = await _client.get(weatherUri)
          .timeout(const Duration(seconds: 15));
      if (weatherResponse.statusCode != 200) {
        throw StateError('Weather provider returned a non-success status.');
      }
      final weather = jsonDecode(weatherResponse.body) as Map<String, dynamic>;
      Map<String, dynamic> airHourly = {};
      try {
        final airResponse = await _client.get(airUri)
            .timeout(const Duration(seconds: 15));
        if (airResponse.statusCode == 200) {
          final air = jsonDecode(airResponse.body) as Map<String, dynamic>;
          airHourly = air['hourly'] as Map<String, dynamic>? ?? {};
        }
      } catch (_) {
        // Temperature, rain and wind remain useful if the air-quality endpoint fails.
      }
      final weatherHourly = weather['hourly'] as Map<String, dynamic>;
      final airIndex = <String, int>{};
      final airTimes = (airHourly['time'] as List? ?? const []).cast<String>();
      for (var i = 0; i < airTimes.length; i++) { airIndex[airTimes[i]] = i; }
      final times = (weatherHourly['time'] as List).cast<String>();
      final hours = <WeatherHour>[];
      for (var i = 0; i < times.length; i++) {
        final time = DateTime.parse(times[i]);
        if (time.isBefore(current) || time.isAfter(current.add(const Duration(hours: 6)))) continue;
        final ai = airIndex[times[i]];
        double? airValue(String key) {
          final values = airHourly[key] as List?;
          return ai == null || values == null || ai >= values.length
              ? null : (values[ai] as num?)?.toDouble();
        }
        num? value(String key) => (weatherHourly[key] as List?)?[i] as num?;
        hours.add(WeatherHour(
          time: time,
          temperatureC: value('temperature_2m')?.toDouble(),
          precipitationProbability: value('precipitation_probability')?.toInt(),
          precipitationMm: value('precipitation')?.toDouble(),
          windSpeedKmh: value('wind_speed_10m')?.toDouble(),
          windGustKmh: value('wind_gusts_10m')?.toDouble(),
          pm10: airValue('pm10'), pm25: airValue('pm2_5'), dust: airValue('dust'),
          pm10Aqi: airValue('us_aqi_pm10')?.round(),
        ));
      }
      final forecast = WeatherForecast(
        latitude: latitude, longitude: longitude, fetchedAt: current,
        hours: hours, isCached: false,
      );
      await _cache.put(key, forecast.toJson());
      return forecast;
    } catch (_) {
      if (cached != null && cached.hours.isNotEmpty) {
        return WeatherForecast(
          latitude: cached.latitude, longitude: cached.longitude,
          fetchedAt: cached.fetchedAt, hours: _nextSixHours(cached.hours, current),
          isCached: true,
        );
      }
      rethrow;
    }
  }

  List<WeatherHour> _nextSixHours(List<WeatherHour> source, DateTime now) =>
      source.where((hour) => !hour.time.isBefore(now) &&
          !hour.time.isAfter(now.add(const Duration(hours: 6)))).toList(growable: false);
}
