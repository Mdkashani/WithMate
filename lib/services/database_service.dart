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
    registerWithMateAdapters();
    await Future.wait([
      Hive.openBox<UserProfilePlaceholder>(HiveBoxes.userProfile),
    ]);
    _initialized = true;
  }

  /// Opens the complete foreground data set after adapters are registered.
  Future<void> openForegroundBoxes() async {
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
    final cutoff = (now ?? DateTime.now()).subtract(Duration(days: retentionDays));
    await _deleteByDate(HiveBoxes.trips, (v) => _dateOf(v, 'timestamp'), cutoff);
    await _deleteByDate(HiveBoxes.checkIns, (v) => _dateOf(v, 'timestamp'), cutoff);
    await _deleteByDate(HiveBoxes.rejectedTrips, (v) => _dateOf(v, 'timestamp'), cutoff);
    await _deleteByDate(HiveBoxes.qualitativePatterns, (v) => _dateOf(v, 'timestamp'), cutoff);
  }

  Future<void> _deleteByDate(String boxName, DateTime? Function(dynamic) dateOf,
      DateTime cutoff) async {
    if (!Hive.isBoxOpen(boxName)) await Hive.openBox<dynamic>(boxName);
    final box = Hive.box<dynamic>(boxName);
    final keys = box.keys.where((key) {
      final date = dateOf(box.get(key));
      return date != null && date.isBefore(cutoff);
    }).toList(growable: false);
    await box.deleteAll(keys);
  }

  DateTime? _dateOf(dynamic value, String field) {
    if (value == null) return null;
    switch (field) {
      case 'timestamp':
        final dynamic date = value.timestamp;
        return date is DateTime ? date : null;
      default:
        return null;
    }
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
    return value.toString();
  }
}

/// Kept private to prevent accidentally opening a typed profile box before the
/// handwritten adapters are wired to the final bootstrap.
class UserProfilePlaceholder {}
