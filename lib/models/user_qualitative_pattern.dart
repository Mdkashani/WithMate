import 'package:hive/hive.dart';

class UserQualitativePattern extends HiveObject {
  DateTime timestamp;
  String text;

  UserQualitativePattern({
    required this.timestamp,
    required this.text,
  });

}

class UserQualitativePatternAdapter extends TypeAdapter<UserQualitativePattern> {
  @override
  final int typeId = 13;

  @override
  UserQualitativePattern read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 2) {
      throw HiveError(
        'UserQualitativePattern record is incomplete: expected 2 fields, got ${values.length}.',
      );
    }
    return UserQualitativePattern(
      timestamp: values[0] as DateTime,
      text: values[1] as String,
    );
  }

  @override
  void write(BinaryWriter writer, UserQualitativePattern obj) {
    writer
      ..writeByte(2);
    writer.write(obj.timestamp);
    writer.write(obj.text);
  }
}
