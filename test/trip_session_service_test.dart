import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:withmate/models/model_adapters.dart';
import 'package:withmate/services/trip_session_service.dart';

void main() {
  late Directory directory;
  late Box<dynamic> trips;
  late Box<dynamic> rejected;
  late TripSessionService session;

  setUp(() async {
    directory = await Directory.systemTemp.createTemp('withmate_trip_session_');
    Hive.init(directory.path);
    registerWithMateAdapters();
    trips = await Hive.openBox<dynamic>('trips');
    rejected = await Hive.openBox<dynamic>('rejected');
    session = TripSessionService(trips: trips, rejectedTrips: rejected);
  });

  tearDown(() async {
    await Hive.close();
    await directory.delete(recursive: true);
  });

  test('requires the complete read-only route sequence before saving a trip', () async {
    session.beginOffer(origin: 'Vanak', fare: 90000, area: 'Tehran', hourlyGoal: 100000);
    expect(session.state, TripSessionState.offerSeen);
    expect(() => session.requestDestinationReading(), throwsStateError);
    session.recordOriginRoute(timeToOriginMinutes: 10, distanceToOriginKm: 3);
    session.requestDestinationReading();
    session.recordDestination('Tajrish');
    final result = await session.recordDestinationRoute(
        timeToDestinationMinutes: 35, distanceToDestinationKm: 11);
    expect(result.trip.totalTimeMinutes, 35);
    expect(result.trip.totalDistanceKm, 11);
    expect(result.deliveryLegMinutes, 25);
    expect(result.trip.rank, 'gold');
    expect(trips.length, 1);
    expect(session.state, TripSessionState.idle);
  });

  test('rejected offer is stored without creating a ranked trip', () async {
    session.beginOffer(origin: 'Vanak', fare: 20000, area: 'Tehran', hourlyGoal: 100000);
    await session.reject(reason: 'lowFare');
    expect(rejected.length, 1);
    expect(trips.length, 0);
    expect(session.state, TripSessionState.idle);
  });
}
