import 'package:hive/hive.dart';

import '../utils/constants.dart';

class AppSettingsService {
  AppSettingsService(this._box);
  final Box<dynamic> _box;

  String get themeMode => _box.get('themeMode', defaultValue: 'dark') as String;
  String get localeCode => _box.get('localeCode', defaultValue: 'fa') as String;
  bool get shiftActive => _box.get('shiftActive', defaultValue: false) as bool;
  bool get shiftPaused => _box.get('shiftPaused', defaultValue: false) as bool;

  Future<void> setThemeMode(String value) => _box.put('themeMode', value);
  Future<void> setLocaleCode(String value) => _box.put('localeCode', value);
  Future<void> setValue(String key, Object? value) => _box.put(key, value);
  T getValue<T>(String key, {required T defaultValue}) =>
      _box.get(key, defaultValue: defaultValue) as T;

  double? get todayOverrideHourlyGoal {
    final date = _box.get('goalOverrideDate') as String?;
    if (date != _todayKey()) return null;
    final value = _box.get('goalOverrideValue');
    return value is num ? value.toDouble() : null;
  }

  Future<void> setShiftActive(bool value) => _box.put('shiftActive', value);
  Future<void> setShiftPaused(bool value) => _box.put('shiftPaused', value);

  Future<void> setTodayHourlyGoalOverride(double value) async {
    await _box.put('goalOverrideDate', _todayKey());
    await _box.put('goalOverrideValue', value);
  }

  bool notificationEnabled(String key, {bool defaultValue = true}) =>
      _box.get('notif_$key', defaultValue: defaultValue) as bool;

  Future<void> setNotificationEnabled(String key, bool enabled) =>
      _box.put('notif_$key', enabled);

  static String _todayKey() {
    final now = DateTime.now();
    return '${now.year.toString().padLeft(4, '0')}-'
        '${now.month.toString().padLeft(2, '0')}-'
        '${now.day.toString().padLeft(2, '0')}';
  }
}
