import 'package:hive/hive.dart';

class Challenge extends HiveObject {
  String id;
  int requiredTrips;
  double reward;
  DateTime deadline;
  bool isActive;
  int completedTrips;

  Challenge({
    required this.id,
    required this.requiredTrips,
    required this.reward,
    required this.deadline,
    required this.isActive,
    this.completedTrips = 0,
  });
}

class ChallengeAdapter extends TypeAdapter<Challenge> {
  @override
  final int typeId = 6;

  @override
  Challenge read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    return Challenge(
      id: values[0] as String,
      requiredTrips: values[1] as int,
      reward: (values[2] as num).toDouble(),
      deadline: values[3] as DateTime,
      isActive: values[4] as bool,
      completedTrips: values.length > 5 ? values[5] as int : 0,
    );
  }

  @override
  void write(BinaryWriter writer, Challenge obj) {
    writer
      ..writeByte(6);
    writer.write(obj.id);
    writer.write(obj.requiredTrips);
    writer.write(obj.reward);
    writer.write(obj.deadline);
    writer.write(obj.isActive);
    writer.write(obj.completedTrips);
  }
}
