import 'dart:convert';

import 'package:hive/hive.dart';
import 'package:hive_flutter/hive_flutter.dart';

import '../models/daily_summary.dart';
import '../models/model_adapters.dart';
import '../models/trip.dart';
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
    final tripsBox = Hive.isBoxOpen(HiveBoxes.trips)
        ? Hive.box<dynamic>(HiveBoxes.trips) : null;
    final summariesBox = Hive.isBoxOpen(HiveBoxes.dailySummaries)
        ? Hive.box<dynamic>(HiveBoxes.dailySummaries) : null;
    final trips = tripsBox?.values.whereType<Trip>().map(_tripToJson).toList() ?? [];
    final summaries = summariesBox?.values.whereType<DailySummary>()
        .map(_summaryToJson).toList() ?? [];
    return jsonEncode({'trips': trips, 'dailySummaries': summaries});
  }

  Map<String, dynamic> _tripToJson(Trip trip) => {
    'id': trip.id, 'fare': trip.fare,
    'timestamp': trip.timestamp.toIso8601String(),
    'isChallenge': trip.isChallenge, 'area': trip.area, 'rank': trip.rank,
    'hourlyEarnings': trip.hourlyEarnings,
    'totalTimeMinutes': trip.totalTimeMinutes,
    'totalDistanceKm': trip.totalDistanceKm,
  };

  Map<String, dynamic> _summaryToJson(DailySummary summary) => {
    'date': summary.date, 'totalTrips': summary.totalTrips,
    'totalEarnings': summary.totalEarnings, 'totalReward': summary.totalReward,
    'deductions': summary.deductions, 'netIncome': summary.netIncome,
    'bestHour': summary.bestHour, 'worstHour': summary.worstHour,
    'averageFare': summary.averageFare, 'hourlyRanksJson': summary.hourlyRanksJson,
  };
}
