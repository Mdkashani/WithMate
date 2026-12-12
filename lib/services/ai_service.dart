import 'package:hive/hive.dart';

import '../models/ai_insights.dart';
import '../models/challenge.dart';
import '../models/check_in.dart';
import '../models/daily_summary.dart';
import '../models/rejected_trip.dart';
import '../models/shift.dart';
import '../models/trip.dart';
import '../models/user_qualitative_pattern.dart';

class AiService {
  AiService({
    required this.trips,
    required this.shifts,
    required this.checkIns,
    required this.challenges,
    required this.summaries,
    required this.rejectedTrips,
    required this.qualitativePatterns,
    required this.insights,
  });

  final Box<dynamic> trips;
  final Box<dynamic> shifts;
  final Box<dynamic> checkIns;
  final Box<dynamic> challenges;
  final Box<dynamic> summaries;
  final Box<dynamic> rejectedTrips;
  final Box<dynamic> qualitativePatterns;
  final Box<dynamic> insights;

  static const int minDaysTracked = 7;
  static const int minTripsTracked = 20;
  static const int shortTripMinutesThreshold = 15;
  static const int minRejectionsTracked = 5;
  static const int minQualitativeNotesForKeywords = 5;

  Future<AiInsights> recompute() async {
    final tripRecords = trips.values.whereType<Trip>().toList();
    final shiftRecords = shifts.values.whereType<Shift>().toList();
    final checkInRecords = checkIns.values.whereType<CheckIn>().toList();
    final challengeRecords = challenges.values.whereType<Challenge>().toList();
    final summaryRecords = summaries.values.whereType<DailySummary>().toList();
    final rejectionRecords = rejectedTrips.values.whereType<RejectedTrip>().toList();
    final notes = qualitativePatterns.values.whereType<UserQualitativePattern>().toList()
      ..sort((a, b) => b.timestamp.compareTo(a.timestamp));

    final trackedDays = summaryRecords.map((s) => s.date).toSet().length;
    final enoughDays = trackedDays >= minDaysTracked;
    final enoughTrips = tripRecords.length >= minTripsTracked;

    String? bestHour;
    String? bestArea;
    String? bestWeekday;
    if (enoughDays && enoughTrips) {
      final hourly = <int, List<double>>{};
      final areas = <String, List<double>>{};
      for (final trip in tripRecords) {
        hourly.putIfAbsent(trip.timestamp.hour, () => []).add(trip.hourlyEarnings);
        areas.putIfAbsent(trip.area, () => []).add(trip.fare);
      }
      final hourMeans = hourly.map((hour, values) => MapEntry(
          hour, values.reduce((a, b) => a + b) / values.length));
      if (hourMeans.isNotEmpty) {
        final entry = hourMeans.entries.reduce((a, b) => a.value >= b.value ? a : b);
        bestHour = '${entry.key.toString().padLeft(2, '0')}:00';
      }
      final areaMeans = areas.map((area, values) => MapEntry(
          area, values.reduce((a, b) => a + b) / values.length));
      if (areaMeans.isNotEmpty) {
        bestArea = areaMeans.entries.reduce((a, b) => a.value >= b.value ? a : b).key;
      }
      final weekdays = <int, List<double>>{};
      for (final shift in shiftRecords) {
        try {
          final weekday = DateTime.parse(shift.date).weekday;
          weekdays.putIfAbsent(weekday, () => []).add(shift.currentIncome);
        } catch (_) {
          // Ignore legacy/non-ISO date keys rather than guessing their weekday.
        }
      }
      if (weekdays.isNotEmpty) {
        const names = {1:'دوشنبه',2:'سه‌شنبه',3:'چهارشنبه',4:'پنجشنبه',5:'جمعه',6:'شنبه',7:'یکشنبه'};
        final means = weekdays.map((day, values) => MapEntry(
            day, values.reduce((a, b) => a + b) / values.length));
        bestWeekday = names[means.entries.reduce((a, b) => a.value >= b.value ? a : b).key];
      }
    }

    final energyByHour = <int, List<int>>{};
    for (final checkIn in checkInRecords) {
      energyByHour.putIfAbsent(checkIn.timestamp.hour, () => []).add(checkIn.energyLevel);
    }
    int? energyDipHour;
    double? averageEnergy;
    if (checkInRecords.isNotEmpty) {
      averageEnergy = checkInRecords.fold<double>(0, (sum, c) => sum + c.energyLevel) /
          checkInRecords.length;
      if (energyByHour.isNotEmpty) {
        final means = energyByHour.map((hour, values) => MapEntry(
            hour, values.reduce((a, b) => a + b) / values.length));
        energyDipHour = means.entries.reduce((a, b) => a.value <= b.value ? a : b).key;
      }
    }

    final completedChallenges = challengeRecords.where((c) => c.completedTrips >= c.requiredTrips).length;
    final challengeRate = challengeRecords.isEmpty ? null : completedChallenges / challengeRecords.length;
    final dailyIncome = summaryRecords.isEmpty ? null : summaryRecords
        .fold<double>(0, (sum, s) => sum + s.netIncome) / summaryRecords.length;

    final shortTrips = tripRecords.where((t) => t.totalTimeMinutes > 0 &&
        t.totalTimeMinutes < shortTripMinutesThreshold).toList();
    final longTrips = tripRecords.where((t) => t.totalTimeMinutes >= shortTripMinutesThreshold).toList();
    double? meanHourly(List<Trip> list) => list.isEmpty ? null :
        list.fold<double>(0, (sum, t) => sum + t.hourlyEarnings) / list.length;

    final rejectionCounts = <String, int>{};
    for (final rejection in rejectionRecords) {
      rejectionCounts.update(rejection.reason, (v) => v + 1, ifAbsent: () => 1);
    }
    String? topReason;
    double? topShare;
    if (rejectionCounts.isNotEmpty) {
      final top = rejectionCounts.entries.reduce((a, b) => a.value >= b.value ? a : b);
      topReason = top.key;
      topShare = top.value / rejectionRecords.length;
    }
    final lowFares = rejectionRecords.where((r) => r.reason == 'lowFare' && r.fare != null)
        .map((r) => r.fare!).toList();
    final farOrigins = rejectionRecords.where((r) => r.reason == 'farOrigin' && r.myDistanceToOrigin != null)
        .map((r) => r.myDistanceToOrigin!).toList();
    double? average(List<double> values) => values.isEmpty ? null :
        values.reduce((a, b) => a + b) / values.length;
    final rejectionHours = <int, int>{};
    final rejectionWeekdays = <int, int>{};
    for (final rejection in rejectionRecords) {
      rejectionHours.update(rejection.timestamp.hour, (v) => v + 1, ifAbsent: () => 1);
      rejectionWeekdays.update(rejection.timestamp.weekday, (v) => v + 1, ifAbsent: () => 1);
    }
    int? peakHour;
    String? peakWeekday;
    if (rejectionHours.isNotEmpty) {
      peakHour = rejectionHours.entries.reduce((a, b) => a.value >= b.value ? a : b).key;
    }
    if (rejectionWeekdays.isNotEmpty) {
      const names = {1:'دوشنبه',2:'سه‌شنبه',3:'چهارشنبه',4:'پنجشنبه',5:'جمعه',6:'شنبه',7:'یکشنبه'};
      peakWeekday = names[rejectionWeekdays.entries.reduce((a, b) => a.value >= b.value ? a : b).key];
    }

    final keywordCounts = <String, int>{};
    const stopWords = {'و','در','به','از','که','را','با','برای','این','آن','من','بود','شد','می','یک','هم','اما','یا','the','and','for','with'};
    for (final note in notes) {
      final perNote = note.text.toLowerCase()
          .replaceAll(RegExp(r'[^آ-یa-zA-Z0-9\s]'), ' ')
          .split(RegExp(r'\s+')).where((word) => word.length > 2 && !stopWords.contains(word)).toSet();
      for (final word in perNote) {
        keywordCounts.update(word, (v) => v + 1, ifAbsent: () => 1);
      }
    }
    final List<MapEntry<String, int>> keywords =
        notes.length < minQualitativeNotesForKeywords
            ? <MapEntry<String, int>>[]
            : (keywordCounts.entries.where((e) => e.value > 1).toList()
              ..sort((a, b) => b.value.compareTo(a.value)));

    final result = AiInsights(
      bestHour: bestHour,
      bestArea: bestArea,
      bestWeekday: bestWeekday,
      energyDipHour: energyDipHour,
      challengeSuccessRate: challengeRate,
      averageDailyIncome: dailyIncome,
      averageWeeklyIncome: dailyIncome == null ? null : dailyIncome * 7,
      averageMonthlyIncome: dailyIncome == null ? null : dailyIncome * 30,
      shortTripAverageHourlyEarnings: meanHourly(shortTrips),
      longTripAverageHourlyEarnings: meanHourly(longTrips),
      topRejectionReason: rejectionRecords.length >= minRejectionsTracked ? topReason : null,
      topRejectionShare: rejectionRecords.length >= minRejectionsTracked ? topShare : null,
      averageLowFare: rejectionRecords.length >= minRejectionsTracked ? average(lowFares) : null,
      averageFarOriginDistance: rejectionRecords.length >= minRejectionsTracked ? average(farOrigins) : null,
      rejectionPeakHour: rejectionRecords.length >= minRejectionsTracked ? peakHour : null,
      rejectionPeakWeekday: rejectionRecords.length >= minRejectionsTracked ? peakWeekday : null,
      lastQualitativeNotes: notes.take(3).map((n) => n.text).toList(),
      topQualitativeKeywords: keywords.take(3).map((e) => e.key).toList(),
      lowFareRejectionCount: rejectionCounts['lowFare'] ?? 0,
      farDistanceRejectionCount: rejectionCounts['farDistance'] ?? 0,
      farOriginRejectionCount: rejectionCounts['farOrigin'] ?? 0,
      otherRejectionCount: rejectionCounts['other'] ?? 0,
      shortTripCount: shortTrips.length,
      longTripCount: longTrips.length,
      averageEnergyLevel: averageEnergy,
      hasEnoughRejections: rejectionRecords.length >= minRejectionsTracked,
      hasEnoughQualitativeNotes: notes.length >= minQualitativeNotesForKeywords,
      totalTrackedDays: trackedDays,
      totalTrackedTrips: tripRecords.length,
      totalRejections: rejectionRecords.length,
      totalQualitativeNotes: notes.length,
      hasEnoughDays: enoughDays,
      hasEnoughTrips: enoughTrips,
    );
    await insights.put('current', result);
    return result;
  }
}
