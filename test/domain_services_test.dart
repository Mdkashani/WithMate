import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:withmate/models/model_adapters.dart';
import 'package:withmate/models/trip.dart';
import 'package:withmate/services/jalali_date.dart';
import 'package:withmate/services/memory_service.dart';
import 'package:withmate/services/ranking_service.dart';
import 'package:withmate/services/template_learning_service.dart';

void main() {
  test('ranking applies uncertainty buffer and exact medal thresholds', () {
    final hourly = RankingService.hourlyEarnings(fare: 90000, totalTimeMinutes: 30);
    expect(hourly, closeTo(90000 / (30 * 1.15 / 60), 0.001));
    expect(RankingService.rank(hourlyEarnings: 150, hourlyGoal: 100), 'diamond');
    expect(RankingService.rank(hourlyEarnings: 100, hourlyGoal: 100), 'gold');
    expect(RankingService.rank(hourlyEarnings: 70, hourlyGoal: 100), 'silver');
    expect(RankingService.rank(hourlyEarnings: 69, hourlyGoal: 100), 'bronze');
    expect(RankingService.rank(hourlyEarnings: 1, hourlyGoal: 0), 'silver');
  });

  group('TemplateLearningService', () {
    late Directory directory;
    late Box<dynamic> box;
    late TemplateLearningService learning;

    setUp(() async {
      directory = await Directory.systemTemp.createTemp('withmate_templates_');
      Hive.init(directory.path);
      registerWithMateAdapters();
      box = await Hive.openBox<dynamic>('templates');
      learning = TemplateLearningService(box);
    });

    tearDown(() async {
      await Hive.close();
      await directory.delete(recursive: true);
    });

    test('each offer field requires three independent confirmations', () async {
      for (var i = 0; i < 3; i++) {
        await learning.confirm(appPackage: 'sample', field: TripFieldType.origin,
            xRatio: .2, yRatio: .3);
        await learning.confirm(appPackage: 'sample', field: TripFieldType.fare,
            xRatio: .8, yRatio: .8);
      }
      for (var i = 0; i < 2; i++) {
        await learning.confirm(appPackage: 'sample', field: TripFieldType.destination,
            xRatio: .5, yRatio: .5);
      }
      expect(learning.templateFor('sample')!.isLearned, isFalse);
      await learning.confirm(appPackage: 'sample', field: TripFieldType.destination,
          xRatio: .5, yRatio: .5);
      expect(learning.templateFor('sample')!.isLearned, isTrue);
    });
  });

  test('daily memory summary uses saved trips and Jalali date key', () async {
    final directory = await Directory.systemTemp.createTemp('withmate_memory_');
    Hive.init(directory.path);
    registerWithMateAdapters();
    final trips = await Hive.openBox<dynamic>('trips');
    final checkIns = await Hive.openBox<dynamic>('checkins');
    final summaries = await Hive.openBox<dynamic>('summaries');
    final currentYear = JalaliDate.currentJalaliYear;
    final now = JalaliDate.toGregorian(currentYear, 1, 1).add(const Duration(hours: 10));
    final expectedDate = '${currentYear.toString().padLeft(4, '0')}-01-01';
    await trips.put('t1', Trip(id: 't1', fare: 90000, timestamp: now,
        isChallenge: false, area: 'Tehran', rank: 'gold', hourlyEarnings: 120000));
    final service = MemoryService(trips: trips, checkIns: checkIns, summaries: summaries);
    final summary = await service.buildAndSaveTodaySummary(now: now, totalReward: 10000, deductions: 5000);
    expect(summary.date, expectedDate);
    expect(summary.totalEarnings, 90000);
    expect(summary.netIncome, 95000);
    expect(summaries.get(expectedDate), isNotNull);
    await Hive.close();
    await directory.delete(recursive: true);
  });
}
