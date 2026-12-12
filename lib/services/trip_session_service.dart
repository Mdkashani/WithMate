import 'package:hive/hive.dart';
import 'package:uuid/uuid.dart';

import '../models/rejected_trip.dart';
import '../models/trip.dart';
import 'ranking_service.dart';

enum TripSessionState { idle, offerSeen, originTimingDone, awaitingDestinationReading }

class RankedTripResult {
  const RankedTripResult({required this.trip, required this.rank, required this.etaMinutes, required this.distanceKm});
  final Trip trip;
  final String rank;
  final int etaMinutes;
  final double distanceKm;
}

/// Coordinates the read-only offer → Neshan timing → destination → Neshan
/// timing flow. It never accepts or interacts with another delivery app.
class TripSessionService {
  TripSessionService({required this.trips, required this.rejectedTrips, Uuid? uuid})
      : _uuid = uuid ?? Uuid();

  final Box<dynamic> trips;
  final Box<dynamic> rejectedTrips;
  final Uuid _uuid;

  TripSessionState state = TripSessionState.idle;
  String? _origin;
  String? _destination;
  double? _fare;
  String _area = '';
  double _timeToOrigin = 0;
  double _distanceToOrigin = 0;
  double _hourlyGoal = 0;

  void beginOffer({required String origin, required double fare,
      required String area, required double hourlyGoal}) {
    if (state != TripSessionState.idle) {
      throw StateError('A trip session is already active.');
    }
    if (origin.trim().isEmpty || fare < 0 || hourlyGoal < 0) {
      throw ArgumentError('Offer origin, fare and hourly goal are invalid.');
    }
    _origin = origin;
    _fare = fare;
    _area = area;
    _hourlyGoal = hourlyGoal;
    state = TripSessionState.offerSeen;
  }

  void recordOriginRoute({required double timeToOriginMinutes,
      required double distanceToOriginKm}) {
    _requireState(TripSessionState.offerSeen);
    if (timeToOriginMinutes < 0 || distanceToOriginKm < 0) {
      throw ArgumentError('Route time and distance cannot be negative.');
    }
    _timeToOrigin = timeToOriginMinutes;
    _distanceToOrigin = distanceToOriginKm;
    state = TripSessionState.originTimingDone;
  }

  void requestDestinationReading() {
    _requireState(TripSessionState.originTimingDone);
    state = TripSessionState.awaitingDestinationReading;
  }

  void recordDestination(String destination) {
    _requireState(TripSessionState.awaitingDestinationReading);
    if (destination.trim().isEmpty) throw ArgumentError('Destination is required.');
    _destination = destination;
  }

  Future<RankedTripResult> recordDestinationRoute({
    required double timeToDestinationMinutes,
    required double distanceToDestinationKm,
  }) async {
    _requireState(TripSessionState.awaitingDestinationReading);
    if (_destination == null) throw StateError('Destination has not been read yet.');
    if (timeToDestinationMinutes < 0 || distanceToDestinationKm < 0) {
      throw ArgumentError('Route time and distance cannot be negative.');
    }
    final totalMinutes = timeToDestinationMinutes.round();
    final deliveryLegMinutes = RankingService.originToDestinationMinutes(
      timeToOriginMinutes: _timeToOrigin,
      timeToDestinationMinutes: timeToDestinationMinutes,
    ).round();
    final hourly = RankingService.hourlyEarnings(fare: _fare!, totalTimeMinutes: totalMinutes);
    final rank = RankingService.rank(hourlyEarnings: hourly, hourlyGoal: _hourlyGoal);
    final trip = Trip(
      id: _uuid.v4(), fare: _fare!, timestamp: DateTime.now(), isChallenge: false,
      area: _area, rank: rank, hourlyEarnings: hourly,
      totalTimeMinutes: totalMinutes,
      totalDistanceKm: distanceToDestinationKm,
    );
    await trips.put(trip.id, trip);
    final result = RankedTripResult(
      trip: trip, rank: rank, etaMinutes: totalMinutes,
      distanceKm: trip.totalDistanceKm,
    );
    // The delivery-leg duration is derived separately from total offer-to-dropoff ETA.
    assert(deliveryLegMinutes >= 0);
    _reset();
    return result;
  }

  Future<void> reject({required String reason, double? distanceToOriginKm}) async {
    if (state == TripSessionState.idle) throw StateError('There is no offer to reject.');
    const reasons = {'lowFare', 'farDistance', 'farOrigin', 'other'};
    if (!reasons.contains(reason)) throw ArgumentError.value(reason, 'reason');
    await rejectedTrips.add(RejectedTrip(
      timestamp: DateTime.now(), origin: _origin ?? '', fare: _fare,
      reason: reason, myDistanceToOrigin: distanceToOriginKm ?? _distanceToOrigin,
    ));
    _reset();
  }

  void cancel() => _reset();

  void _requireState(TripSessionState expected) {
    if (state != expected) throw StateError('Expected $expected but session is $state.');
  }

  void _reset() {
    state = TripSessionState.idle;
    _origin = null;
    _destination = null;
    _fare = null;
    _area = '';
    _timeToOrigin = 0;
    _distanceToOrigin = 0;
    _hourlyGoal = 0;
  }
}
