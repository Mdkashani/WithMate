import 'package:hive/hive.dart';

class Trip extends HiveObject {
  String id;
  double fare;
  DateTime timestamp;
  bool isChallenge;
  String area;
  String rank;
  double hourlyEarnings;
  int totalTimeMinutes;
  double totalDistanceKm;

  Trip({
    required this.id,
    required this.fare,
    required this.timestamp,
    required this.isChallenge,
    required this.area,
    required this.rank,
    required this.hourlyEarnings,
    this.totalTimeMinutes = 0,
    this.totalDistanceKm = 0.0,
  });
}

class TripAdapter extends TypeAdapter<Trip> {
  @override
  final int typeId = 5;

  @override
  Trip read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    return Trip(
      id: values[0] as String,
      fare: (values[1] as num).toDouble(),
      timestamp: values[2] as DateTime,
      isChallenge: values[3] as bool,
      area: values[4] as String,
      rank: values[5] as String,
      hourlyEarnings: (values[6] as num).toDouble(),
      totalTimeMinutes: values.length > 7 ? values[7] as int : 0,
      totalDistanceKm: values.length > 8 ? (values[8] as num).toDouble() : 0.0,
    );
  }

  @override
  void write(BinaryWriter writer, Trip obj) {
    writer
      ..writeByte(9);
    writer.write(obj.id);
    writer.write(obj.fare);
    writer.write(obj.timestamp);
    writer.write(obj.isChallenge);
    writer.write(obj.area);
    writer.write(obj.rank);
    writer.write(obj.hourlyEarnings);
    writer.write(obj.totalTimeMinutes);
    writer.write(obj.totalDistanceKm);
  }
}
