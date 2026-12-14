import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:withmate/models/trip.dart';
import 'package:withmate/services/database_service.dart';
import 'package:withmate/services/trip_session_service.dart';
import 'package:withmate/utils/constants.dart';

void main() {
  late Directory tempDir;

  setUpAll(() async {
    tempDir = await Directory.systemTemp.createTemp('withmate_trip_duplicate_test');
    Hive.init(tempDir.path);
    Hive.registerAdapter(TripAdapter());
    await Hive.openBox<Trip>(HiveBoxes.trips);
  });

  tearDownAll(() async {
    await Hive.close();
    if (await tempDir.exists()) await tempDir.delete(recursive: true);
  });

  test('duplicate Neshan events during persistence save exactly one trip', () async {
    final service = TripSessionService.instance;
    final before = DatabaseService.allTrips().length;

    service.handleDeliveryAppReading(originText: 'مبدأ', fareText: '100000');
    await service.handleNeshanReading(['10 دقیقه', '2 کیلومتر']);
    service.handleDeliveryAppReading(destinationText: 'مقصد');

    await Future.wait([
      service.handleNeshanReading(['25 دقیقه', '5 کیلومتر']),
      service.handleNeshanReading(['25 دقیقه', '5 کیلومتر']),
    ]);

    expect(DatabaseService.allTrips(), hasLength(before + 1));
  });
}
