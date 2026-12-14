import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/ranking_service.dart';

void main() {
  group('income goal period normalization', () {
    test('daily goal remains unchanged in Persian and English', () {
      expect(RankingService.dailyEquivalentGoal(amount: 700000, goalType: 'روزانه'), 700000);
      expect(RankingService.dailyEquivalentGoal(amount: 700000, goalType: 'Daily'), 700000);
    });

    test('weekly goal is converted to a daily equivalent', () {
      expect(RankingService.dailyEquivalentGoal(amount: 700000, goalType: 'هفتگی'), 100000);
      expect(RankingService.dailyEquivalentGoal(amount: 700000, goalType: 'Weekly'), 100000);
    });

    test('monthly goal is converted to a 30-day daily equivalent', () {
      expect(RankingService.dailyEquivalentGoal(amount: 3000000, goalType: 'ماهانه'), 100000);
      expect(RankingService.dailyEquivalentGoal(amount: 3000000, goalType: 'Monthly'), 100000);
    });
  });
}
