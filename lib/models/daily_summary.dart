import 'package:hive/hive.dart';

class DailySummary extends HiveObject {
  String date;
  int totalTrips;
  double totalEarnings;
  double totalReward;
  double deductions;
  double netIncome;
  String? bestHour;
  String? worstHour;
  double averageFare;
  String hourlyRanksJson;

  DailySummary({
    required this.date,
    required this.totalTrips,
    required this.totalEarnings,
    required this.totalReward,
    required this.deductions,
    required this.netIncome,
    required this.bestHour,
    required this.worstHour,
    required this.averageFare,
    required this.hourlyRanksJson,
  });

}

class DailySummaryAdapter extends TypeAdapter<DailySummary> {
  @override
  final int typeId = 8;

  @override
  DailySummary read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 10) {
      throw HiveError(
        'DailySummary record is incomplete: expected 10 fields, got ${values.length}.',
      );
    }
    return DailySummary(
      date: values[0] as String,
      totalTrips: values[1] as int,
      totalEarnings: (values[2] as num).toDouble(),
      totalReward: (values[3] as num).toDouble(),
      deductions: (values[4] as num).toDouble(),
      netIncome: (values[5] as num).toDouble(),
      bestHour: values[6] as String?,
      worstHour: values[7] as String?,
      averageFare: (values[8] as num).toDouble(),
      hourlyRanksJson: values[9] as String,
    );
  }

  @override
  void write(BinaryWriter writer, DailySummary obj) {
    writer
      ..writeByte(10);
    writer.write(obj.date);
    writer.write(obj.totalTrips);
    writer.write(obj.totalEarnings);
    writer.write(obj.totalReward);
    writer.write(obj.deductions);
    writer.write(obj.netIncome);
    writer.write(obj.bestHour);
    writer.write(obj.worstHour);
    writer.write(obj.averageFare);
    writer.write(obj.hourlyRanksJson);
  }
}
