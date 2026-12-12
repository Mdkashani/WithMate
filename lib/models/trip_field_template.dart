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

  TripFieldTemplate({
    required this.appPackage,
    required this.originXRatio,
    required this.originYRatio,
    required this.destinationXRatio,
    required this.destinationYRatio,
    required this.fareXRatio,
    required this.fareYRatio,
    required this.confirmedCount,
  });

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
      throw HiveError(
        'TripFieldTemplate record is incomplete: expected 8 fields, got ${values.length}.',
      );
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
    );
  }

  @override
  void write(BinaryWriter writer, TripFieldTemplate obj) {
    writer
      ..writeByte(8);
    writer.write(obj.appPackage);
    writer.write(obj.originXRatio);
    writer.write(obj.originYRatio);
    writer.write(obj.destinationXRatio);
    writer.write(obj.destinationYRatio);
    writer.write(obj.fareXRatio);
    writer.write(obj.fareYRatio);
    writer.write(obj.confirmedCount);
  }
}
