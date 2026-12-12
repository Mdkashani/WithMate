import 'package:hive/hive.dart';

class AiInsights extends HiveObject {
  String? bestHour;
  String? bestArea;
  String? bestWeekday;
  int? energyDipHour;
  double? challengeSuccessRate;
  double? averageDailyIncome;
  double? averageWeeklyIncome;
  double? averageMonthlyIncome;
  double? shortTripAverageHourlyEarnings;
  double? longTripAverageHourlyEarnings;
  String? topRejectionReason;
  double? topRejectionShare;
  double? averageLowFare;
  double? averageFarOriginDistance;
  int? rejectionPeakHour;
  String? rejectionPeakWeekday;
  List<String> lastQualitativeNotes;
  List<String> topQualitativeKeywords;
  int lowFareRejectionCount;
  int farDistanceRejectionCount;
  int farOriginRejectionCount;
  int otherRejectionCount;
  int shortTripCount;
  int longTripCount;
  double? averageEnergyLevel;
  double? bestHourAverageEarnings;
  double? bestAreaAverageFare;
  int totalTrackedDays;
  int totalTrackedTrips;
  int totalRejections;
  int totalQualitativeNotes;
  bool hasEnoughDays;
  bool hasEnoughTrips;

  AiInsights({
    this.bestHour,
    this.bestArea,
    this.bestWeekday,
    this.energyDipHour,
    this.challengeSuccessRate,
    this.averageDailyIncome,
    this.averageWeeklyIncome,
    this.averageMonthlyIncome,
    this.shortTripAverageHourlyEarnings,
    this.longTripAverageHourlyEarnings,
    this.topRejectionReason,
    this.topRejectionShare,
    this.averageLowFare,
    this.averageFarOriginDistance,
    this.rejectionPeakHour,
    this.rejectionPeakWeekday,
    required this.lastQualitativeNotes,
    required this.topQualitativeKeywords,
    required this.lowFareRejectionCount,
    required this.farDistanceRejectionCount,
    required this.farOriginRejectionCount,
    required this.otherRejectionCount,
    required this.shortTripCount,
    required this.longTripCount,
    this.averageEnergyLevel,
    this.bestHourAverageEarnings,
    this.bestAreaAverageFare,
    required this.totalTrackedDays,
    required this.totalTrackedTrips,
    required this.totalRejections,
    required this.totalQualitativeNotes,
    required this.hasEnoughDays,
    required this.hasEnoughTrips,
  });
}

class AiInsightsAdapter extends TypeAdapter<AiInsights> {
  @override
  final int typeId = 11;

  @override
  AiInsights read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    return AiInsights(
      bestHour: values[0] as String?,
      bestArea: values[1] as String?,
      bestWeekday: values[2] as String?,
      energyDipHour: values[3] as int?,
      challengeSuccessRate: (values[4] as num?)?.toDouble(),
      averageDailyIncome: (values[5] as num?)?.toDouble(),
      averageWeeklyIncome: (values[6] as num?)?.toDouble(),
      averageMonthlyIncome: (values[7] as num?)?.toDouble(),
      shortTripAverageHourlyEarnings: (values[8] as num?)?.toDouble(),
      longTripAverageHourlyEarnings: (values[9] as num?)?.toDouble(),
      topRejectionReason: values[10] as String?,
      topRejectionShare: (values[11] as num?)?.toDouble(),
      averageLowFare: (values[12] as num?)?.toDouble(),
      averageFarOriginDistance: (values[13] as num?)?.toDouble(),
      rejectionPeakHour: values[14] as int?,
      rejectionPeakWeekday: values[15] as String?,
      lastQualitativeNotes: (values[16] as List).cast<String>(),
      topQualitativeKeywords: (values[17] as List).cast<String>(),
      lowFareRejectionCount: values[18] as int,
      farDistanceRejectionCount: values[19] as int,
      farOriginRejectionCount: values[20] as int,
      otherRejectionCount: values[21] as int,
      shortTripCount: values[22] as int,
      longTripCount: values[23] as int,
      averageEnergyLevel: (values[24] as num?)?.toDouble(),
      bestHourAverageEarnings: (values[25] as num?)?.toDouble(),
      bestAreaAverageFare: (values[26] as num?)?.toDouble(),
      totalTrackedDays: values[27] as int,
      totalTrackedTrips: values[28] as int,
      totalRejections: values[29] as int,
      totalQualitativeNotes: values[30] as int,
      hasEnoughDays: values[31] as bool,
      hasEnoughTrips: values[32] as bool,
    );
  }

  @override
  void write(BinaryWriter writer, AiInsights obj) {
    writer
      ..writeByte(33);
    writer.write(obj.bestHour);
    writer.write(obj.bestArea);
    writer.write(obj.bestWeekday);
    writer.write(obj.energyDipHour);
    writer.write(obj.challengeSuccessRate);
    writer.write(obj.averageDailyIncome);
    writer.write(obj.averageWeeklyIncome);
    writer.write(obj.averageMonthlyIncome);
    writer.write(obj.shortTripAverageHourlyEarnings);
    writer.write(obj.longTripAverageHourlyEarnings);
    writer.write(obj.topRejectionReason);
    writer.write(obj.topRejectionShare);
    writer.write(obj.averageLowFare);
    writer.write(obj.averageFarOriginDistance);
    writer.write(obj.rejectionPeakHour);
    writer.write(obj.rejectionPeakWeekday);
    writer.write(obj.lastQualitativeNotes);
    writer.write(obj.topQualitativeKeywords);
    writer.write(obj.lowFareRejectionCount);
    writer.write(obj.farDistanceRejectionCount);
    writer.write(obj.farOriginRejectionCount);
    writer.write(obj.otherRejectionCount);
    writer.write(obj.shortTripCount);
    writer.write(obj.longTripCount);
    writer.write(obj.averageEnergyLevel);
    writer.write(obj.bestHourAverageEarnings);
    writer.write(obj.bestAreaAverageFare);
    writer.write(obj.totalTrackedDays);
    writer.write(obj.totalTrackedTrips);
    writer.write(obj.totalRejections);
    writer.write(obj.totalQualitativeNotes);
    writer.write(obj.hasEnoughDays);
    writer.write(obj.hasEnoughTrips);
  }
}
