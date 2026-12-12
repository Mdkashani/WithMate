import 'package:hive/hive.dart';

class EnergyState extends HiveObject {
  int level;
  DateTime lastUpdated;

  EnergyState({
    required this.level,
    required this.lastUpdated,
  });

}

class EnergyStateAdapter extends TypeAdapter<EnergyState> {
  @override
  final int typeId = 3;

  @override
  EnergyState read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 2) {
      throw HiveError(
        'EnergyState record is incomplete: expected 2 fields, got ${values.length}.',
      );
    }
    return EnergyState(
      level: values[0] as int,
      lastUpdated: values[1] as DateTime,
    );
  }

  @override
  void write(BinaryWriter writer, EnergyState obj) {
    writer
      ..writeByte(2);
    writer.write(obj.level);
    writer.write(obj.lastUpdated);
  }
}
