import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:withmate/models/daily_summary.dart';
import 'package:withmate/models/model_adapters.dart';
import 'package:withmate/models/trip.dart';
import 'package:withmate/services/ai_service.dart';

void main() {
  late Directory directory;
  late Box<dynamic> trips, shifts, checkIns, challenges, summaries, rejected, notes, insights;

  setUp(() async {
    directory = await Directory.systemTemp.createTemp('withmate_ai_');
    Hive.init(directory.path);
    registerWithMateAdapters();
    trips = await Hive.openBox<dynamic>('trips');
    shifts = await Hive.openBox<dynamic>('shifts');
    checkIns = await Hive.openBox<dynamic>('checkins');
    challenges = await Hive.openBox<dynamic>('challenges');
    summaries = await Hive.openBox<dynamic>('summaries');
    rejected = await Hive.openBox<dynamic>('rejected');
    notes = await Hive.openBox<dynamic>('notes');
    insights = await Hive.openBox<dynamic>('insights');
  });

  tearDown(() async {
    await Hive.close();
    await directory.delete(recursive: true);
  });

  test('does not expose best-hour insight before minimum data thresholds', () async {
    await trips.put('one', Trip(id: 'one', fare: 100, timestamp: DateTime(2026, 1, 1, 9),
        isChallenge: false, area: 'A', rank: 'gold', hourlyEarnings: 200));
    final service = AiService(trips: trips, shifts: shifts, checkIns: checkIns,
        challenges: challenges, summaries: summaries, rejectedTrips: rejected,
        qualitativePatterns: notes, insights: insights);
    final result = await service.recompute();
    expect(result.hasEnoughTrips, isFalse);
    expect(result.hasEnoughDays, isFalse);
    expect(result.bestHour, isNull);
    expect(insights.get('current'), isA<Object>());
  });

  test('publishes statistical best-hour only after seven days and twenty trips', () async {
    for (var day = 1; day <= 7; day++) {
      await summaries.put('day$day', DailySummary(date: '1405-01-${day.toString().padLeft(2, '0')}',
          totalTrips: 3, totalEarnings: 300, totalReward: 0, deductions: 0,
          netIncome: 300, averageFare: 100, hourlyRanksJson: '{}'));
    }
    for (var i = 0; i < 20; i++) {
      await trips.put('trip$i', Trip(id: 'trip$i', fare: 100,
          timestamp: DateTime(2026, 3, 21, i.isEven ? 9 : 12), isChallenge: false,
          area: i.isEven ? 'A' : 'B', rank: 'gold', hourlyEarnings: i.isEven ? 200 : 100,
          totalTimeMinutes: i.isEven ? 10 : 30));
    }
    final service = AiService(trips: trips, shifts: shifts, checkIns: checkIns,
        challenges: challenges, summaries: summaries, rejectedTrips: rejected,
        qualitativePatterns: notes, insights: insights);
    final result = await service.recompute();
    expect(result.hasEnoughDays, isTrue);
    expect(result.hasEnoughTrips, isTrue);
    expect(result.bestHour, '09:00');
    expect(result.shortTripCount, 10);
    expect(result.longTripCount, 10);
  });
}
