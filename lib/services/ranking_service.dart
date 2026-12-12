class RankingService {
  RankingService._();
  static const double timeUncertaintyBuffer = 0.15;

  static double hourlyEarnings({required double fare, required int totalTimeMinutes}) {
    if (totalTimeMinutes <= 0) return 0;
    return fare / (totalTimeMinutes * (1 + timeUncertaintyBuffer) / 60);
  }

  static double originToDestinationMinutes({
    required double timeToOriginMinutes,
    required double timeToDestinationMinutes,
  }) => (timeToDestinationMinutes - timeToOriginMinutes).clamp(0, double.infinity).toDouble();

  static double hourlyGoal({required double dailyGoal, required double workHours}) {
    if (dailyGoal <= 0 || workHours <= 0) return 0;
    return dailyGoal / workHours;
  }

  static double recomputeHourlyGoal({
    required double newDailyGoal,
    required double earnedSoFar,
    required double hoursRemaining,
  }) {
    if (hoursRemaining <= 0) return 0;
    return ((newDailyGoal - earnedSoFar) / hoursRemaining).clamp(0, double.infinity).toDouble();
  }

  static String rank({required double hourlyEarnings, required double hourlyGoal}) {
    if (hourlyGoal <= 0) return 'silver';
    final ratio = hourlyEarnings / hourlyGoal;
    if (ratio >= 1.5) return 'diamond';
    if (ratio >= 1) return 'gold';
    if (ratio >= 0.7) return 'silver';
    return 'bronze';
  }

  static String rankLabel(String rank) => switch (rank) {
    'diamond' => 'الماس',
    'gold' => 'طلا',
    'silver' => 'نقره',
    'bronze' => 'برنز',
    _ => 'نقره',
  };
}
