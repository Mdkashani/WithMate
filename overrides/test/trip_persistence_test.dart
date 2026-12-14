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
    tempDir = await Directory.systemTemp.createTemp('withmate_trip_persistence_test');
    Hive.init(tempDir.path);
    Hive.registerAdapter(TripAdapter());
    await Hive.openBox<Trip>(HiveBoxes.trips);
  });

  tearDownAll(() async {
    await Hive.close();
    if (await tempDir.exists()) await tempDir.delete(recursive: true);
  });

  test('completed trip is persisted before it is published as ranked', () async {
    final service = TripSessionService.instance;
    final published = <Trip>[];
    final subscription = service.onTripRanked.listen(published.add);

    service.handleDeliveryAppReading(originText: 'مبدأ', fareText: '100000');
    await service.handleNeshanReading(['10 دقیقه', '2 کیلومتر']);
    service.handleDeliveryAppReading(destinationText: 'مقصد');
    await service.handleNeshanReading(['25 دقیقه', '5 کیلومتر']);
    // The broadcast stream delivers asynchronously; let its queued event run.
    await Future<void>.delayed(Duration.zero);

    expect(DatabaseService.allTrips(), hasLength(1));
    expect(published, hasLength(1));
    expect(published.single.fare, 100000);
    expect(published.single.totalTimeMinutes, 25);
    expect(published.single.totalDistanceKm, 5);

    await subscription.cancel();
  });
}
