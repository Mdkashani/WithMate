import 'package:hive/hive.dart';

class UserProfile extends HiveObject {
  String name;
  String country;
  String city;
  String incomeGoalType;
  double incomeGoalAmount;
  double debtAmount;
  double dailyRepayment;
  String workArea;
  int workStartHour;
  int workEndHour;
  bool onboardingCompleted;

  UserProfile({
    required this.name,
    required this.country,
    required this.city,
    required this.incomeGoalType,
    required this.incomeGoalAmount,
    required this.debtAmount,
    required this.dailyRepayment,
    required this.workArea,
    required this.workStartHour,
    required this.workEndHour,
    required this.onboardingCompleted,
  });

}

class UserProfileAdapter extends TypeAdapter<UserProfile> {
  @override
  final int typeId = 1;

  @override
  UserProfile read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 11) {
      throw HiveError(
        'UserProfile record is incomplete: expected 11 fields, got ${values.length}.',
      );
    }
    return UserProfile(
      name: values[0] as String,
      country: values[1] as String,
      city: values[2] as String,
      incomeGoalType: values[3] as String,
      incomeGoalAmount: (values[4] as num).toDouble(),
      debtAmount: (values[5] as num).toDouble(),
      dailyRepayment: (values[6] as num).toDouble(),
      workArea: values[7] as String,
      workStartHour: values[8] as int,
      workEndHour: values[9] as int,
      onboardingCompleted: values[10] as bool,
    );
  }

  @override
  void write(BinaryWriter writer, UserProfile obj) {
    writer
      ..writeByte(11);
    writer.write(obj.name);
    writer.write(obj.country);
    writer.write(obj.city);
    writer.write(obj.incomeGoalType);
    writer.write(obj.incomeGoalAmount);
    writer.write(obj.debtAmount);
    writer.write(obj.dailyRepayment);
    writer.write(obj.workArea);
    writer.write(obj.workStartHour);
    writer.write(obj.workEndHour);
    writer.write(obj.onboardingCompleted);
  }
}
