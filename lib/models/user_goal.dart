import 'package:hive/hive.dart';

class UserGoal extends HiveObject {
  String id;
  String title;
  double targetAmount;
  double currentAmount;
  DateTime deadline;

  UserGoal({
    required this.id,
    required this.title,
    required this.targetAmount,
    required this.currentAmount,
    required this.deadline,
  });

  double get progressRatio => targetAmount <= 0
      ? 0
      : (currentAmount / targetAmount).clamp(0.0, 1.0).toDouble();

  bool get isComplete => currentAmount >= targetAmount;

}

class UserGoalAdapter extends TypeAdapter<UserGoal> {
  @override
  final int typeId = 7;

  @override
  UserGoal read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 5) {
      throw HiveError(
        'UserGoal record is incomplete: expected 5 fields, got ${values.length}.',
      );
    }
    return UserGoal(
      id: values[0] as String,
      title: values[1] as String,
      targetAmount: (values[2] as num).toDouble(),
      currentAmount: (values[3] as num).toDouble(),
      deadline: values[4] as DateTime,
    );
  }

  @override
  void write(BinaryWriter writer, UserGoal obj) {
    writer
      ..writeByte(5);
    writer.write(obj.id);
    writer.write(obj.title);
    writer.write(obj.targetAmount);
    writer.write(obj.currentAmount);
    writer.write(obj.deadline);
  }
}
