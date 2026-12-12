import 'weather_service.dart';

class WeatherAlertThresholds {
  const WeatherAlertThresholds({
    this.rainProbabilityPercent = 60,
    this.strongWindKmh = 30,
    this.strongGustKmh = 40,
    this.coldTemperatureC = 2,
    this.hotTemperatureC = 35,
    this.pm10AqiWarning = 101,
    this.dustUgM3,
  });

  final int rainProbabilityPercent;
  final double strongWindKmh;
  final double strongGustKmh;
  final double coldTemperatureC;
  final double hotTemperatureC;
  /// US AQI PM10 category 101+ is unhealthy for sensitive groups.
  final int pm10AqiWarning;
  /// Must be set only after selecting and validating the relevant provider
  /// metric/unit for the deployment. Null disables dust threshold alerts.
  final double? dustUgM3;
}

class WeatherWarning {
  const WeatherWarning({required this.code, required this.hour, required this.messageKey});
  final String code;
  final DateTime hour;
  final String messageKey;
}

class WeatherAlertService {
  const WeatherAlertService({this.thresholds = const WeatherAlertThresholds()});
  final WeatherAlertThresholds thresholds;

  List<WeatherWarning> evaluate(WeatherForecast forecast) {
    final warnings = <WeatherWarning>[];
    for (final hour in forecast.hours) {
      if ((hour.precipitationMm ?? 0) > 0 ||
          (hour.precipitationProbability ?? 0) >= thresholds.rainProbabilityPercent) {
        warnings.add(WeatherWarning(code: 'rain', hour: hour.time, messageKey: 'weatherRainWarning'));
      }
      if ((hour.windSpeedKmh ?? 0) >= thresholds.strongWindKmh ||
          (hour.windGustKmh ?? 0) >= thresholds.strongGustKmh) {
        warnings.add(WeatherWarning(code: 'strongWind', hour: hour.time, messageKey: 'weatherWindWarning'));
      }
      if (hour.temperatureC != null && hour.temperatureC! <= thresholds.coldTemperatureC) {
        warnings.add(WeatherWarning(code: 'cold', hour: hour.time, messageKey: 'weatherColdWarning'));
      }
      if (hour.temperatureC != null && hour.temperatureC! >= thresholds.hotTemperatureC) {
        warnings.add(WeatherWarning(code: 'heat', hour: hour.time, messageKey: 'weatherHeatWarning'));
      }
      if ((hour.pm10Aqi ?? 0) >= thresholds.pm10AqiWarning ||
          (thresholds.dustUgM3 != null && hour.dust != null &&
          hour.dust! >= thresholds.dustUgM3!)) {
        warnings.add(WeatherWarning(code: 'dust', hour: hour.time, messageKey: 'weatherDustWarning'));
      }
    }
    return warnings;
  }
}
