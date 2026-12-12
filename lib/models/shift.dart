import 'package:hive/hive.dart';

class Shift extends HiveObject {
  String id;
  String date;
  double currentIncome;
  int completedTrips;

  Shift({
    required this.id,
    required this.date,
    required this.currentIncome,
    required this.completedTrips,
  });

}

class ShiftAdapter extends TypeAdapter<Shift> {
  @override
  final int typeId = 2;

  @override
  Shift read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 4) {
      throw HiveError(
        'Shift record is incomplete: expected 4 fields, got ${values.length}.',
      );
    }
    return Shift(
      id: values[0] as String,
      date: values[1] as String,
      currentIncome: (values[2] as num).toDouble(),
      completedTrips: values[3] as int,
    );
  }

  @override
  void write(BinaryWriter writer, Shift obj) {
    writer
      ..writeByte(4);
    writer.write(obj.id);
    writer.write(obj.date);
    writer.write(obj.currentIncome);
    writer.write(obj.completedTrips);
  }
}
