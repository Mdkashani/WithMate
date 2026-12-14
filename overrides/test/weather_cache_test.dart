import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/models/weather_models.dart';

void main() {
  test('weather cache round-trip preserves hourly and daily forecasts', () {
    final now = DateTime(2026, 12, 14, 8);
    final snapshot = WeatherSnapshot(
      latitude: 35.6892,
      longitude: 51.3890,
      current: CurrentWeather(
        temperature: 12,
        apparentTemperature: 10,
        relativeHumidity: 45,
        precipitation: 0.2,
        rain: 0.2,
        snowfall: 0,
        windSpeed: 14,
        windDirection: 90,
        windGusts: 22,
        cloudCover: 30,
        weatherCode: 2,
        time: now,
      ),
      hourly: [
        HourlyWeatherPoint(time: now, temperature: 12, precipitationProbability: 20, windSpeed: 14, weatherCode: 2),
        HourlyWeatherPoint(time: now.add(const Duration(hours: 1)), temperature: 11, precipitationProbability: 60, windSpeed: 18, weatherCode: 61),
      ],
      daily: [
        DailyWeatherPoint(
          date: DateTime(2026, 12, 14), tempMax: 14, tempMin: 5,
          apparentTempMax: 12, precipitationProbabilityMax: 60,
          rainSum: 1.2, snowfallSum: 0, windSpeedMax: 22, windGustsMax: 30,
          sunrise: DateTime(2026, 12, 14, 7), sunset: DateTime(2026, 12, 14, 17),
          uvIndexMax: 2, weatherCode: 61,
        ),
      ],
      fetchedAt: now,
    );

    final restored = WeatherSnapshot.fromCacheJson(snapshot.toCacheJson());

    expect(restored.hourly, hasLength(2));
    expect(restored.hourly[1].temperature, 11);
    expect(restored.hourly[1].precipitationProbability, 60);
    expect(restored.daily, hasLength(1));
    expect(restored.daily.single.tempMin, 5);
    expect(restored.daily.single.windGustsMax, 30);
    expect(restored.fetchedAt, now);
  });
}
