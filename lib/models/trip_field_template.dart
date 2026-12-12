import 'package:hive/hive.dart';

class TripFieldTemplate extends HiveObject {
  String appPackage;
  double originXRatio;
  double originYRatio;
  double destinationXRatio;
  double destinationYRatio;
  double fareXRatio;
  double fareYRatio;
  int confirmedCount;
  int originConfirmedCount;
  int destinationConfirmedCount;
  int fareConfirmedCount;

  TripFieldTemplate({
    required this.appPackage,
    required this.originXRatio,
    required this.originYRatio,
    required this.destinationXRatio,
    required this.destinationYRatio,
    required this.fareXRatio,
    required this.fareYRatio,
    required this.confirmedCount,
    this.originConfirmedCount = 0,
    this.destinationConfirmedCount = 0,
    this.fareConfirmedCount = 0,
  });

  bool get isLearned => originConfirmedCount >= 3 &&
      destinationConfirmedCount >= 3 && fareConfirmedCount >= 3;
}

class TripFieldTemplateAdapter extends TypeAdapter<TripFieldTemplate> {
  @override
  final int typeId = 4;

  @override
  TripFieldTemplate read(BinaryReader reader) {
    final fieldCount = reader.readByte();
    final values = <dynamic>[
      for (var i = 0; i < fieldCount; i++) reader.read(),
    ];
    if (values.length < 8) {
      throw HiveError('TripFieldTemplate record is incomplete: expected 8 fields, got ${values.length}.');
    }
    return TripFieldTemplate(
      appPackage: values[0] as String,
      originXRatio: (values[1] as num).toDouble(),
      originYRatio: (values[2] as num).toDouble(),
      destinationXRatio: (values[3] as num).toDouble(),
      destinationYRatio: (values[4] as num).toDouble(),
      fareXRatio: (values[5] as num).toDouble(),
      fareYRatio: (values[6] as num).toDouble(),
      confirmedCount: values[7] as int,
      originConfirmedCount: values.length > 8 ? values[8] as int : 0,
      destinationConfirmedCount: values.length > 9 ? values[9] as int : 0,
      fareConfirmedCount: values.length > 10 ? values[10] as int : 0,
    );
  }

  @override
  void write(BinaryWriter writer, TripFieldTemplate obj) {
    writer
      ..writeByte(11)
      ..write(obj.appPackage)
      ..write(obj.originXRatio)
      ..write(obj.originYRatio)
      ..write(obj.destinationXRatio)
      ..write(obj.destinationYRatio)
      ..write(obj.fareXRatio)
      ..write(obj.fareYRatio)
      ..write(obj.confirmedCount)
      ..write(obj.originConfirmedCount)
      ..write(obj.destinationConfirmedCount)
      ..write(obj.fareConfirmedCount);
  }
}
