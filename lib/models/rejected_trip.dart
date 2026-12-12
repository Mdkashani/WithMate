import 'package:hive/hive.dart';

class RejectedTrip extends HiveObject {
  DateTime timestamp;
  String origin;
  double? fare;
  String reason;
  double? myDistanceToOrigin;

  RejectedTrip({
    required this.timestamp,
    required this.origin,
    required this.fare,
    required this.reason,
    required this.myDistanceToOrigin,
  });

}

class RejectedTripAdapter extends TypeAdapter<RejectedTrip> {
  @override
  final int typeId = 12;

  @override
  RejectedTrip read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 5) {
      throw HiveError(
        'RejectedTrip record is incomplete: expected 5 fields, got ${values.length}.',
      );
    }
    return RejectedTrip(
      timestamp: values[0] as DateTime,
      origin: values[1] as String,
      fare: (values[2] as num?)?.toDouble(),
      reason: values[3] as String,
      myDistanceToOrigin: (values[4] as num?)?.toDouble(),
    );
  }

  @override
  void write(BinaryWriter writer, RejectedTrip obj) {
    writer
      ..writeByte(5);
    writer.write(obj.timestamp);
    writer.write(obj.origin);
    writer.write(obj.fare);
    writer.write(obj.reason);
    writer.write(obj.myDistanceToOrigin);
  }
}
