import 'package:hive/hive.dart';

class CheckIn extends HiveObject {
  DateTime timestamp;
  int trips;
  double earnings;
  int energyLevel;

  CheckIn({
    required this.timestamp,
    required this.trips,
    required this.earnings,
    required this.energyLevel,
  });

}

class CheckInAdapter extends TypeAdapter<CheckIn> {
  @override
  final int typeId = 9;

  @override
  CheckIn read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 4) {
      throw HiveError(
        'CheckIn record is incomplete: expected 4 fields, got ${values.length}.',
      );
    }
    return CheckIn(
      timestamp: values[0] as DateTime,
      trips: values[1] as int,
      earnings: (values[2] as num).toDouble(),
      energyLevel: values[3] as int,
    );
  }

  @override
  void write(BinaryWriter writer, CheckIn obj) {
    writer
      ..writeByte(4);
    writer.write(obj.timestamp);
    writer.write(obj.trips);
    writer.write(obj.earnings);
    writer.write(obj.energyLevel);
  }
}
