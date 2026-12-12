import 'dart:convert';

import 'package:hive/hive.dart';

import '../models/check_in.dart';
import '../models/daily_summary.dart';
import '../models/trip.dart';
import 'jalali_date.dart';

class MemoryService {
  MemoryService({required this.trips, required this.checkIns, required this.summaries})
      : _trips = trips, _checkIns = checkIns, _summaries = summaries;

  final Box<dynamic> trips;
  final Box<dynamic> checkIns;
  final Box<dynamic> summaries;
  final Box<dynamic> _trips;
  final Box<dynamic> _checkIns;
  final Box<dynamic> _summaries;

  Future<DailySummary> buildAndSaveTodaySummary({
    DateTime? now,
    double totalReward = 0,
    double deductions = 0,
  }) async {
    final current = now ?? DateTime.now();
    final start = DateTime(current.year, current.month, current.day);
    final end = start.add(const Duration(days: 1));
    final todayTrips = _trips.values.whereType<Trip>().where((trip) =>
        !trip.timestamp.isBefore(start) && trip.timestamp.isBefore(end)).toList();
    final todayCheckIns = _checkIns.values.whereType<CheckIn>().where((entry) =>
        !entry.timestamp.isBefore(start) && entry.timestamp.isBefore(end)).toList();
    final totalTrips = todayTrips.isNotEmpty
        ? todayTrips.length
        : todayCheckIns.fold<int>(0, (sum, entry) => sum + entry.trips);
    final earnings = todayTrips.isNotEmpty
        ? todayTrips.fold<double>(0, (sum, trip) => sum + trip.fare)
        : todayCheckIns.fold<double>(0, (sum, entry) => sum + entry.earnings);
    final averageFare = totalTrips == 0 ? 0.0 : earnings / totalTrips;
    final hourly = <int, List<double>>{};
    final ranks = <String, int>{};
    for (final trip in todayTrips) {
      hourly.putIfAbsent(trip.timestamp.hour, () => []).add(trip.hourlyEarnings);
      ranks.update(trip.rank, (count) => count + 1, ifAbsent: () => 1);
    }
    int? bestHour;
    int? worstHour;
    double? bestAverage;
    double? worstAverage;
    for (final entry in hourly.entries) {
      final average = entry.value.reduce((a, b) => a + b) / entry.value.length;
      if (bestAverage == null || average > bestAverage) {
        bestAverage = average;
        bestHour = entry.key;
      }
      if (worstAverage == null || average < worstAverage) {
        worstAverage = average;
        worstHour = entry.key;
      }
    }
    final jalali = JalaliDate.fromGregorian(start);
    final dateKey = '${jalali.year.toString().padLeft(4, '0')}-'
        '${jalali.month.toString().padLeft(2, '0')}-'
        '${jalali.day.toString().padLeft(2, '0')}';
    final summary = DailySummary(
      date: dateKey,
      totalTrips: totalTrips,
      totalEarnings: earnings,
      totalReward: totalReward,
      deductions: deductions,
      netIncome: earnings + totalReward - deductions,
      bestHour: bestHour == null ? null : '${bestHour.toString().padLeft(2, '0')}:00',
      worstHour: worstHour == null ? null : '${worstHour.toString().padLeft(2, '0')}:00',
      averageFare: averageFare,
      hourlyRanksJson: jsonEncode(ranks),
    );
    await _summaries.put(dateKey, summary);
    return summary;
  }
}
