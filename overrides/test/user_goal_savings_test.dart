import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/models/user_goal.dart';

void main() {
  UserGoal makeGoal({
    double target = 300000,
    double current = 60000,
    required DateTime deadline,
  }) => UserGoal(
        id: 'goal-1',
        title: 'Test goal',
        targetAmount: target,
        currentAmount: current,
        deadline: deadline,
      );

  test('remaining amount is divided by inclusive calendar days', () {
    final now = DateTime(2026, 12, 14, 17);
    final goal = makeGoal(deadline: DateTime(2026, 12, 16));
    expect(goal.dailyRequiredAmountAt(now), 80000);
  });

  test('deadline today means the full remaining amount is due today', () {
    final now = DateTime(2026, 12, 14, 17);
    final goal = makeGoal(deadline: DateTime(2026, 12, 14));
    expect(goal.dailyRequiredAmountAt(now), 240000);
  });

  test('completed goals require zero per day', () {
    final now = DateTime(2026, 12, 14);
    final goal = makeGoal(current: 300000, deadline: DateTime(2026, 12, 16));
    expect(goal.dailyRequiredAmountAt(now), 0);
  });

  test('overdue goals require zero per day', () {
    final now = DateTime(2026, 12, 14);
    final goal = makeGoal(deadline: DateTime(2026, 12, 13));
    expect(goal.dailyRequiredAmountAt(now), 0);
    expect(goal.isOverdueAt(now), isTrue);
  });
}
