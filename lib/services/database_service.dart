import 'dart:convert';

import 'package:hive/hive.dart';
import 'package:hive_flutter/hive_flutter.dart';

import '../models/model_adapters.dart';
import '../utils/constants.dart';

class DatabaseService {
  DatabaseService._();
  static final DatabaseService instance = DatabaseService._();
  bool _initialized = false;

  Future<void> initialize() async {
    if (_initialized) return;
    await Hive.initFlutter();
    await openForegroundBoxes();
  }

  /// Opens the complete foreground data set after adapters are registered.
  Future<void> openForegroundBoxes() async {
    if (_initialized) return;
    registerWithMateAdapters();
    await Future.wait([
      Hive.openBox<dynamic>(HiveBoxes.userProfile),
      Hive.openBox<dynamic>(HiveBoxes.shifts),
      Hive.openBox<dynamic>(HiveBoxes.energyState),
      Hive.openBox<dynamic>(HiveBoxes.tripFieldTemplates),
      Hive.openBox<dynamic>(HiveBoxes.trips),
      Hive.openBox<dynamic>(HiveBoxes.challenges),
      Hive.openBox<dynamic>(HiveBoxes.userGoals),
      Hive.openBox<dynamic>(HiveBoxes.dailySummaries),
      Hive.openBox<dynamic>(HiveBoxes.checkIns),
      Hive.openBox<dynamic>(HiveBoxes.calendarEvents),
      Hive.openBox<dynamic>(HiveBoxes.aiInsights),
      Hive.openBox<dynamic>(HiveBoxes.rejectedTrips),
      Hive.openBox<dynamic>(HiveBoxes.qualitativePatterns),
      Hive.openBox<dynamic>(HiveBoxes.appSettings),
      Hive.openBox<dynamic>(HiveBoxes.weatherCache),
      Hive.openBox<dynamic>(HiveBoxes.calendarCache),
    ]);
    _initialized = true;
  }

  Future<void> pruneOlderThan({int retentionDays = 60, DateTime? now}) async {
    if (retentionDays < 0) throw ArgumentError.value(retentionDays, 'retentionDays');
    final cutoff = (now ?? DateTime.now()).subtract(Duration(days: retentionDays));
    await _deleteByDate(HiveBoxes.trips, cutoff);
    await _deleteByDate(HiveBoxes.checkIns, cutoff);
    await _deleteByDate(HiveBoxes.rejectedTrips, cutoff);
    await _deleteByDate(HiveBoxes.qualitativePatterns, cutoff);
  }

  Future<void> _deleteByDate(String boxName, DateTime cutoff) async {
    if (!Hive.isBoxOpen(boxName)) await Hive.openBox<dynamic>(boxName);
    final box = Hive.box<dynamic>(boxName);
    final keys = box.keys.where((key) {
      final value = box.get(key);
      final date = value?.timestamp;
      return date is DateTime && date.isBefore(cutoff);
    }).toList(growable: false);
    await box.deleteAll(keys);
  }

  Future<String> exportFinancialHistoryJson() async {
    final trips = Hive.isBoxOpen(HiveBoxes.trips)
        ? Hive.box<dynamic>(HiveBoxes.trips).values.map(_jsonSafe).toList()
        : <dynamic>[];
    final summaries = Hive.isBoxOpen(HiveBoxes.dailySummaries)
        ? Hive.box<dynamic>(HiveBoxes.dailySummaries).values.map(_jsonSafe).toList()
        : <dynamic>[];
    return jsonEncode({'trips': trips, 'dailySummaries': summaries});
  }

  dynamic _jsonSafe(dynamic value) {
    if (value is DateTime) return value.toIso8601String();
    if (value is Map) return value.map((k, v) => MapEntry(k.toString(), _jsonSafe(v)));
    if (value is Iterable) return value.map(_jsonSafe).toList();
    if (value == null || value is num || value is String || value is bool) return value;
    // Hive model objects are exported by their public fields, not toString().
    if (value is Object) {
      try {
        return {
          'id': value.id,
          'fare': value.fare,
          'timestamp': value.timestamp?.toIso8601String(),
          'rank': value.rank,
          'area': value.area,
          'hourlyEarnings': value.hourlyEarnings,
          'totalTimeMinutes': value.totalTimeMinutes,
          'totalDistanceKm': value.totalDistanceKm,
        }..removeWhere((key, field) => field == null);
      } catch (_) {
        return value.toString();
      }
    }
    return value.toString();
  }
}
