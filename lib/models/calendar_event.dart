import 'package:hive/hive.dart';

class CalendarEvent extends HiveObject {
  DateTime date;
  String type;
  String impact;
  String source;

  CalendarEvent({
    required this.date,
    required this.type,
    required this.impact,
    required this.source,
  });

}

class CalendarEventAdapter extends TypeAdapter<CalendarEvent> {
  @override
  final int typeId = 10;

  @override
  CalendarEvent read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 4) {
      throw HiveError(
        'CalendarEvent record is incomplete: expected 4 fields, got ${values.length}.',
      );
    }
    return CalendarEvent(
      date: values[0] as DateTime,
      type: values[1] as String,
      impact: values[2] as String,
      source: values[3] as String,
    );
  }

  @override
  void write(BinaryWriter writer, CalendarEvent obj) {
    writer
      ..writeByte(4);
    writer.write(obj.date);
    writer.write(obj.type);
    writer.write(obj.impact);
    writer.write(obj.source);
  }
}
