import 'package:hive/hive.dart';

/// Calendar record. Closure provenance fields are appended to preserve the
/// original positional Hive field order.
class CalendarEvent extends HiveObject {
  DateTime date;
  String type;
  String impact;
  String source;
  String scope;
  String status;
  String? sourceUrl;
  DateTime? verifiedAt;
  DateTime? effectiveUntil;
  List<String> affectedInstitutions;
  String region;
  String sourceType;
  List<Map<String, dynamic>> changeHistory;

  CalendarEvent({
    required this.date,
    required this.type,
    required this.impact,
    required this.source,
    this.scope = 'personal',
    this.status = 'user-created',
    this.sourceUrl,
    this.verifiedAt,
    this.effectiveUntil,
    this.affectedInstitutions = const [],
    this.region = '',
    this.sourceType = 'user',
    this.changeHistory = const [],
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
      throw HiveError('CalendarEvent record is incomplete: expected 4 fields, got ${values.length}.');
    }
    return CalendarEvent(
      date: values[0] as DateTime,
      type: values[1] as String,
      impact: values[2] as String,
      source: values[3] as String,
      scope: values.length > 4 ? values[4] as String : 'personal',
      status: values.length > 5 ? values[5] as String : 'user-created',
      sourceUrl: values.length > 6 ? values[6] as String? : null,
      verifiedAt: values.length > 7 ? values[7] as DateTime? : null,
      effectiveUntil: values.length > 8 ? values[8] as DateTime? : null,
      affectedInstitutions: values.length > 9
          ? (values[9] as List).cast<String>()
          : const [],
      region: values.length > 10 ? values[10] as String : '',
      sourceType: values.length > 11 ? values[11] as String : 'user',
      changeHistory: values.length > 12
          ? (values[12] as List).map((item) => (item as Map).cast<String, dynamic>()).toList()
          : const [],
    );
  }

  @override
  void write(BinaryWriter writer, CalendarEvent obj) {
    writer
      ..writeByte(13)
      ..write(obj.date)
      ..write(obj.type)
      ..write(obj.impact)
      ..write(obj.source)
      ..write(obj.scope)
      ..write(obj.status)
      ..write(obj.sourceUrl)
      ..write(obj.verifiedAt)
      ..write(obj.effectiveUntil)
      ..write(obj.affectedInstitutions)
      ..write(obj.region)
      ..write(obj.sourceType)
      ..write(obj.changeHistory);
  }
}
