from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

def edit(path, old, new, label):
    f = root / path
    source = f.read_text(encoding="utf-8")
    if new in source:
        print("Already applied:", label)
        return
    if old not in source:
        raise SystemExit("Patch anchor not found: " + label + " (" + path + ")")
    f.write_text(source.replace(old, new, 1), encoding="utf-8")
    print("Patched:", label)

calculator = r"""import 'ranking_service.dart';

class TripOfferAssessment {
  final double fare;
  final double pickupMinutes;
  final double deliveryMinutes;
  final double pickupDistanceKm;
  final double deliveryDistanceKm;
  final double totalMinutes;
  final double totalDistanceKm;
  final double hourlyEarnings;
  final TripRank rank;
  final bool? recommended;

  const TripOfferAssessment({
    required this.fare,
    required this.pickupMinutes,
    required this.deliveryMinutes,
    required this.pickupDistanceKm,
    required this.deliveryDistanceKm,
    required this.totalMinutes,
    required this.totalDistanceKm,
    required this.hourlyEarnings,
    required this.rank,
    required this.recommended,
  });
}

class TripOfferCalculator {
  static String normalizeDigits(String input) {
    const fa = '۰۱۲۳۴۵۶۷۸۹';
    const ar = '٠١٢٣٤٥٦٧٨٩';
    var output = input;
    for (var i = 0; i < 10; i++) {
      output = output.replaceAll(fa[i], '$i').replaceAll(ar[i], '$i');
    }
    return output;
  }

  static double? parseFare(String? raw) {
    if (raw == null) return null;
    final normalized = normalizeDigits(raw)
        .replaceAll('٫', '.')
        .replaceAll('٬', '')
        .replaceAll(',', '')
        .replaceAll('،', '');
    final value = normalized.replaceAll(RegExp(r'[^0-9.]'), '');
    if (value.isEmpty || '.'.allMatches(value).length > 1) return null;
    final fare = double.tryParse(value);
    if (fare == null || !fare.isFinite || fare <= 0) return null;
    return fare;
  }

  static TripOfferAssessment? evaluate({
    required double fare,
    required double pickupMinutes,
    required double deliveryMinutes,
    required double pickupDistanceKm,
    required double deliveryDistanceKm,
    required double hourlyGoal,
  }) {
    final values = [fare, pickupMinutes, deliveryMinutes, pickupDistanceKm, deliveryDistanceKm, hourlyGoal];
    if (values.any((v) => !v.isFinite) ||
        fare <= 0 || pickupMinutes <= 0 || deliveryMinutes <= 0 ||
        pickupDistanceKm < 0 || deliveryDistanceKm < 0) {
      return null;
    }

    final totalMinutes = pickupMinutes + deliveryMinutes;
    final totalDistance = pickupDistanceKm + deliveryDistanceKm;
    final hourly = RankingService.hourlyEarningsFromTotalTime(
      fare: fare,
      totalTimeMin: totalMinutes,
    );
    final rank = RankingService.rank(
      hourlyEarnings: hourly,
      hourlyGoalValue: hourlyGoal,
    );

    return TripOfferAssessment(
      fare: fare,
      pickupMinutes: pickupMinutes,
      deliveryMinutes: deliveryMinutes,
      pickupDistanceKm: pickupDistanceKm,
      deliveryDistanceKm: deliveryDistanceKm,
      totalMinutes: totalMinutes,
      totalDistanceKm: totalDistance,
      hourlyEarnings: hourly,
      rank: rank,
      recommended: hourlyGoal > 0 ? hourly >= hourlyGoal : null,
    );
  }
}
"""
(root / "lib/services/trip_offer_calculator.dart").write_text(calculator, encoding="utf-8")

test_source = r"""import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/trip_offer_calculator.dart';

void main() {
  group('TripOfferCalculator.parseFare', () {
    test('parses Persian digits and Persian thousands separator', () {
      expect(TripOfferCalculator.parseFare('۱۸۵٬۰۰۰ تومان'), 185000);
    });

    test('parses Arabic digits and comma-separated amounts', () {
      expect(TripOfferCalculator.parseFare('١٨٥,٠٠٠ ریال'), 185000);
    });

    test('rejects empty, zero and malformed values', () {
      expect(TripOfferCalculator.parseFare(null), isNull);
      expect(TripOfferCalculator.parseFare('۰ تومان'), isNull);
      expect(TripOfferCalculator.parseFare('abc'), isNull);
      expect(TripOfferCalculator.parseFare('1.2.3'), isNull);
    });
  });

  test('includes pickup and delivery legs in the hourly estimate', () {
    final result = TripOfferCalculator.evaluate(
      fare: 180000,
      pickupMinutes: 5,
      deliveryMinutes: 25,
      pickupDistanceKm: 2,
      deliveryDistanceKm: 9,
      hourlyGoal: 300000,
    );

    expect(result, isNotNull);
    expect(result!.totalMinutes, 30);
    expect(result.totalDistanceKm, 11);
    expect(result.recommended, isTrue);
    expect(result.hourlyEarnings, closeTo(180000 / (30 * 1.15 / 60), 0.01));
  });

  test('does not make a recommendation without a positive pickup ETA', () {
    final result = TripOfferCalculator.evaluate(
      fare: 180000,
      pickupMinutes: 0,
      deliveryMinutes: 25,
      pickupDistanceKm: 0,
      deliveryDistanceKm: 9,
      hourlyGoal: 300000,
    );
    expect(result, isNull);
  });

  test('keeps recommendation undecided when no hourly goal is configured', () {
    final result = TripOfferCalculator.evaluate(
      fare: 180000,
      pickupMinutes: 5,
      deliveryMinutes: 25,
      pickupDistanceKm: 2,
      deliveryDistanceKm: 9,
      hourlyGoal: 0,
    );
    expect(result, isNotNull);
    expect(result!.recommended, isNull);
  });
}
"""
(root / "test").mkdir(parents=True, exist_ok=True)
(root / "test/trip_offer_calculator_test.dart").write_text(test_source, encoding="utf-8")

edit("lib/services/trip_session_service.dart",
    "import 'ranking_service.dart';",
    "import 'ranking_service.dart';\nimport 'trip_offer_calculator.dart';",
    "import direct offer calculator")

edit("lib/services/trip_session_service.dart",
    "  static String _normalizeDigits(String input) {",
    """  /// Keep the offer available for quick-reject logging while route calls
  /// are still running. This does not request location or wait for Neshan.
  void beginDirectOffer({required String originText, required String fareText}) {
    final fare = TripOfferCalculator.parseFare(fareText);
    if (fare == null) return;
    _originText = originText;
    _fare = fare;
    _phase = _SessionPhase.offerSeen;
  }

  /// Rank an offer directly from the two route legs. This path does not
  /// depend on opening Neshan twice or waiting for later screen transitions.
  Future<void> rankDirectOffer({
    required String originText,
    required String destinationText,
    required String fareText,
    required double pickupMinutes,
    required double pickupDistanceKm,
    required double deliveryMinutes,
    required double deliveryDistanceKm,
  }) async {
    final fare = TripOfferCalculator.parseFare(fareText);
    final goal = hourlyGoalProvider();
    if (_phase == _SessionPhase.idle || fare == null || goal <= 0 || !goal.isFinite) return;
    final assessment = TripOfferCalculator.evaluate(
      fare: fare,
      pickupMinutes: pickupMinutes,
      deliveryMinutes: deliveryMinutes,
      pickupDistanceKm: pickupDistanceKm,
      deliveryDistanceKm: deliveryDistanceKm,
      hourlyGoal: goal,
    );
    if (assessment == null) return;

    final trip = Trip(
      id: DateTime.now().microsecondsSinceEpoch.toString(),
      fare: assessment.fare,
      timestamp: DateTime.now(),
      isChallenge: false,
      area: originText + ' → ' + destinationText,
      rank: assessment.rank.key,
      hourlyEarnings: assessment.hourlyEarnings,
      totalTimeMinutes: assessment.totalMinutes,
      totalDistanceKm: assessment.totalDistanceKm,
    );
    await DatabaseService.addTrip(trip);
    _tripRankedController.add(trip);
    _reset();
  }

  static String _normalizeDigits(String input) {""",
    "add direct offer state and ranking")

edit("lib/services/location_service.dart",
    "  static Future<Position?> getCurrentPosition() async {",
    """  /// Reads a fresh position only when permission is already granted.
  /// Unlike ensurePermission(), this never opens a permission prompt from
  /// the background accessibility flow while another app is in foreground.
  static Future<Position?> getCurrentPositionIfPermitted() async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) return null;
      final permission = await Geolocator.checkPermission();
      if (permission != LocationPermission.whileInUse &&
          permission != LocationPermission.always) {
        return null;
      }
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
      ).timeout(const Duration(seconds: 4));
      await AppSettingsService.setLastKnownLocation(position.latitude, position.longitude);
      return position;
    } catch (_) {
      return null;
    }
  }

  static Future<Position?> getCurrentPosition() async {""",
    "add non-prompting current GPS lookup")

edit("lib/main.dart",
    "import 'services/ranking_service.dart';",
    "import 'services/ranking_service.dart';\nimport 'services/location_service.dart';",
    "import location service")

edit("lib/main.dart",
    """      TripSessionService.instance.handleDeliveryAppReading(
        originText: result['origin'],
        fareText: result['fare'],
        destinationText: result['destination'],
      );
      final routeInfo = await _resolveRoute(result['origin'], result['destination']);
      await FlutterOverlayWindow.shareData({'type': 'tripFields', ...result, ...routeInfo});""",
    """      await _processOffer(
        appPackage: appPackage,
        origin: result['origin'],
        destination: result['destination'],
        fare: result['fare'],
      );""",
    "use direct offer pipeline for learned apps")

edit("lib/main.dart",
    """      case 'rejectOffer':
        TripSessionService.instance.rejectCurrentOffer(data['reason'] as String);
        break;""",
    """      case 'confirmedOffer':
        _processOffer(
          appPackage: data['package'] as String? ?? 'unknown',
          origin: data['origin'] as String?,
          destination: data['destination'] as String?,
          fare: data['fare'] as String?,
        );
        break;
      case 'rejectOffer':
        _offerGeneration++;
        TripSessionService.instance.rejectCurrentOffer(data['reason'] as String);
        break;""",
    "process the first manually confirmed offer")

main_path = root / "lib/main.dart"
main_source = main_path.read_text(encoding="utf-8")
start_anchor = "/// Resolves the extracted origin/destination text to coordinates (Neshan"
resolver_start = main_source.find(start_anchor)
if resolver_start < 0:
    raise SystemExit("Patch anchor not found: route resolver section (lib/main.dart)")
resolver_end = main_source.index("\nclass WithMateApp", resolver_start)
new_resolver = r"""String? _lastOfferFingerprint;
DateTime? _lastOfferProcessedAt;
int _offerGeneration = 0;

/// Sends the offer to the overlay immediately, then enriches it with route
/// data. Duplicate accessibility events for the same visible offer are
/// ignored briefly so they cannot create duplicate trip records.
Future<void> _processOffer({
  required String appPackage,
  required String? origin,
  required String? destination,
  required String? fare,
}) async {
  if (origin == null || destination == null || fare == null ||
      origin.trim().isEmpty || destination.trim().isEmpty) {
    await FlutterOverlayWindow.shareData({
      'type': 'tripFields',
      'origin': origin,
      'destination': destination,
      'fare': fare,
      'routeStatus': 'invalid',
      'routeMessage': 'اطلاعات مبدأ، مقصد یا کرایه کامل دریافت نشد.',
    });
    return;
  }

  final fingerprint = appPackage + '|' + origin.trim() + '|' +
      destination.trim() + '|' + fare.trim();
  final now = DateTime.now();
  if (_lastOfferFingerprint == fingerprint &&
      _lastOfferProcessedAt != null &&
      now.difference(_lastOfferProcessedAt!) < const Duration(seconds: 20)) {
    return;
  }
  _lastOfferFingerprint = fingerprint;
  _lastOfferProcessedAt = now;
  final generation = ++_offerGeneration;
  TripSessionService.instance.beginDirectOffer(
    originText: origin,
    fareText: fare,
  );

  await FlutterOverlayWindow.shareData({
    'type': 'tripFields',
    'origin': origin,
    'destination': destination,
    'fare': fare,
    'routeStatus': 'calculating',
    'routeMessage': 'در حال دریافت مسیر و زمان رسیدن به مبدأ...',
  });

  Map<String, dynamic> routeInfo;
  try {
    routeInfo = await _resolveRoute(origin, destination)
        .timeout(const Duration(seconds: 12));
  } catch (_) {
    routeInfo = {
      'routeStatus': 'failed',
      'routeMessage': 'دریافت مسیر در زمان مجاز انجام نشد. اتصال اینترنت و کلید نشان را بررسی کنید.',
    };
  }

  if (generation != _offerGeneration) return;
  await FlutterOverlayWindow.shareData({
    'type': 'tripFields',
    'origin': origin,
    'destination': destination,
    'fare': fare,
    ...routeInfo,
  });

  if (routeInfo['routeStatus'] != 'ready') return;
  final goal = TripSessionService.instance.hourlyGoalProvider();
  if (goal <= 0 || !goal.isFinite) {
    await FlutterOverlayWindow.shareData({
      'type': 'tripFields',
      'origin': origin,
      'destination': destination,
      'fare': fare,
      ...routeInfo,
      'routeStatus': 'partial',
      'routeMessage': 'برای پیشنهاد قبول یا رد، ابتدا هدف درآمد ساعتی را در WithMate تنظیم کنید.',
    });
    return;
  }
  final pickupMinutes = (routeInfo['pickupEtaMinutes'] as num?)?.toDouble();
  final deliveryMinutes = (routeInfo['deliveryEtaMinutes'] as num?)?.toDouble();
  final pickupKm = (routeInfo['pickupDistanceKm'] as num?)?.toDouble();
  final deliveryKm = (routeInfo['deliveryDistanceKm'] as num?)?.toDouble();
  if (pickupMinutes == null || deliveryMinutes == null ||
      pickupKm == null || deliveryKm == null) {
    await FlutterOverlayWindow.shareData({
      'type': 'tripFields',
      'origin': origin,
      'destination': destination,
      'fare': fare,
      ...routeInfo,
      'routeStatus': 'partial',
      'routeMessage': 'مسیر سفارش دریافت شد، اما زمان یا فاصله رسیدن به مبدأ کامل نیست.',
    });
    return;
  }

  if (generation != _offerGeneration) return;
  await TripSessionService.instance.rankDirectOffer(
    originText: origin,
    destinationText: destination,
    fareText: fare,
    pickupMinutes: pickupMinutes,
    pickupDistanceKm: pickupKm,
    deliveryMinutes: deliveryMinutes,
    deliveryDistanceKm: deliveryKm,
  );
}

/// Resolves both route legs: rider's current position -> pickup, then
/// pickup -> destination. The second leg is also sent to the mini-map.
Future<Map<String, dynamic>> _resolveRoute(
  String? originText,
  String? destinationText,
) async {
  if (originText == null || destinationText == null) {
    return {
      'routeStatus': 'invalid',
      'routeMessage': 'مبدأ یا مقصد سفارش خالی است.',
    };
  }
  if (NeshanConfig.apiKey.isEmpty) {
    return {
      'routeStatus': 'failed',
      'routeMessage': 'کلید سرویس مسیریابی نشان در این نسخه تنظیم نشده است.',
    };
  }

  final livePosition = await LocationService.getCurrentPositionIfPermitted();
  final rider = livePosition != null
      ? GeoPoint(livePosition.latitude, livePosition.longitude)
      : AppSettingsService.lastKnownLocation();
  final center = rider ?? AppSettingsService.manualCityCoords() ??
      const GeoPoint(35.6892, 51.3890);

  try {
    final searches = await Future.wait([
      NeshanService.search(
        originText,
        centerLat: center.latitude,
        centerLng: center.longitude,
      ).timeout(const Duration(seconds: 5)),
      NeshanService.search(
        destinationText,
        centerLat: center.latitude,
        centerLng: center.longitude,
      ).timeout(const Duration(seconds: 5)),
    ]);
    if (searches[0].isEmpty || searches[1].isEmpty) {
      return {
        'routeStatus': 'failed',
        'routeMessage': 'یکی از نشانی‌ها در نشان پیدا نشد؛ متن مبدأ و مقصد را بررسی کنید.',
      };
    }

    final originLoc = searches[0].first['location'] as Map<String, dynamic>?;
    final destLoc = searches[1].first['location'] as Map<String, dynamic>?;
    if (originLoc == null || destLoc == null ||
        originLoc['x'] is! num || originLoc['y'] is! num ||
        destLoc['x'] is! num || destLoc['y'] is! num) {
      return {
        'routeStatus': 'failed',
        'routeMessage': 'مختصات معتبر برای مبدأ یا مقصد از نشان دریافت نشد.',
      };
    }

    final originLat = (originLoc['y'] as num).toDouble();
    final originLng = (originLoc['x'] as num).toDouble();
    final destLat = (destLoc['y'] as num).toDouble();
    final destLng = (destLoc['x'] as num).toDouble();

    await AppSettingsService.setCurrentTripDestination(
      destinationText: destinationText,
      lat: destLat,
      lng: destLng,
    );

    final deliveryFuture = NeshanService.getRoute(
      originLat: originLat,
      originLng: originLng,
      destLat: destLat,
      destLng: destLng,
    ).timeout(const Duration(seconds: 6));

    final pickupFuture = rider == null
        ? Future<NeshanRoute?>.value(null)
        : NeshanService.getRoute(
            originLat: rider.latitude,
            originLng: rider.longitude,
            destLat: originLat,
            destLng: originLng,
          ).timeout(const Duration(seconds: 6));

    final results = await Future.wait([pickupFuture, deliveryFuture]);
    final pickupRoute = results[0];
    final deliveryRoute = results[1];
    if (deliveryRoute == null ||
        deliveryRoute.durationSeconds <= 0 ||
        deliveryRoute.distanceMeters <= 0) {
      return {
        'routeStatus': 'failed',
        'routeMessage': 'نشان مسیر بین مبدأ و مقصد را برنگرداند.',
      };
    }

    final deliveryMinutes = deliveryRoute.durationSeconds / 60;
    final deliveryKm = deliveryRoute.distanceMeters / 1000;
    final pickupMinutes = pickupRoute != null && pickupRoute.durationSeconds > 0
        ? pickupRoute.durationSeconds / 60
        : null;
    final pickupKm = pickupRoute != null && pickupRoute.distanceMeters > 0
        ? pickupRoute.distanceMeters / 1000
        : null;
    final complete = pickupMinutes != null && pickupKm != null;

    return {
      'routeStatus': complete ? 'ready' : 'partial',
      'routeMessage': complete
          ? 'مسیر و زمان رسیدن به مبدأ محاسبه شد. زمان مسیر نشان فعلاً با پروفایل خودروست و باید با مسیر موتورسیکلت تطبیق داده شود.'
          : 'مسیر مبدأ تا مقصد آماده است؛ برای توصیه اقتصادی، موقعیت فعلی راننده و مسیر تا مبدأ هم لازم است.',
      'pickupEtaMinutes': pickupMinutes,
      'pickupDistanceKm': pickupKm,
      'deliveryEtaMinutes': deliveryMinutes,
      'deliveryDistanceKm': deliveryKm,
      'etaMinutes': complete ? pickupMinutes + deliveryMinutes : null,
      'distanceKm': complete ? pickupKm + deliveryKm : null,
      'routePoints': deliveryRoute.polylinePoints,
      'originLat': originLat,
      'originLng': originLng,
      'destinationLat': destLat,
      'destinationLng': destLng,
    };
  } catch (_) {
    return {
      'routeStatus': 'failed',
      'routeMessage': 'خطا یا وقفه در سرویس نشان رخ داد؛ تحلیل این سفارش متوقف شد.',
    };
  }
}
"""
main_source = main_source[:resolver_start] + new_resolver + main_source[resolver_end:]
main_path.write_text(main_source, encoding="utf-8")
print("Patched: direct route pipeline and terminal route states")

overlay_path = root / "lib/overlay/profitability_overlay.dart"
overlay = overlay_path.read_text(encoding="utf-8")
def overlay_edit(old, new, label):
    global overlay
    if new in overlay:
        print("Already applied:", label)
        return
    if old not in overlay:
        raise SystemExit("Overlay anchor not found: " + label)
    overlay = overlay.replace(old, new, 1)
    print("Patched overlay:", label)

overlay_edit(
    "  String _confirmField = 'origin';",
    "  String _confirmField = 'origin';\n  final Map<String, String> _selectedOfferFields = {};",
    "store selected offer text",
)
overlay_edit(
    "          _confirmField = 'origin';",
    "          _confirmField = 'origin';\n          _selectedOfferFields.clear();",
    "reset selected text for a new offer",
)
overlay_edit(
    """    if (_confirmField == 'origin') {
      setState(() => _confirmField = 'destination');
    } else if (_confirmField == 'destination') {
      setState(() => _confirmField = 'fare');
    } else {""",
    """    _selectedOfferFields[_confirmField] = block.text.trim();
    if (_confirmField == 'origin') {
      setState(() => _confirmField = 'destination');
    } else if (_confirmField == 'destination') {
      setState(() => _confirmField = 'fare');
    } else {
      FlutterOverlayWindow.shareData({
        'type': 'confirmedOffer',
        'package': _confirmPackage,
        'origin': _selectedOfferFields['origin'],
        'destination': _selectedOfferFields['destination'],
        'fare': _selectedOfferFields['fare'],
      });
      setState(() {
        _origin = _selectedOfferFields['origin'];
        _destination = _selectedOfferFields['destination'];
        _fare = _parseNumber(_selectedOfferFields['fare']);
        _etaMinutes = null;
        _distanceKm = null;
        _rank = null;
      });""",
    "send the current learned offer for immediate analysis",
)

overlay_edit(
    "  double? _distanceKm;\n  TripRank? _rank;",
    """  double? _distanceKm;
  double? _pickupEtaMinutes;
  String? _routeStatus;
  String? _routeMessage;
  List<List<double>> _routePoints = [];
  TripRank? _rank;""",
    "route state",
)
overlay_edit(
    "          _distanceKm = _parseNumber(data['distanceKm']?.toString());\n          _rank = null;",
    """          _distanceKm = _parseNumber(data['distanceKm']?.toString());
          _pickupEtaMinutes = _parseNumber(data['pickupEtaMinutes']?.toString());
          _routeStatus = data['routeStatus'] as String?;
          _routeMessage = data['routeMessage'] as String?;
          final rawPoints = data['routePoints'] as List?;
          _routePoints = rawPoints == null
              ? []
              : rawPoints.map((point) => (point as List)
                  .map((value) => (value as num).toDouble()).toList()).toList();
          _rank = null;""",
    "receive route data",
)
overlay_edit(
    "                distanceKm: _distanceKm,\n                rank: _rank,",
    """                distanceKm: _distanceKm,
                pickupEtaMinutes: _pickupEtaMinutes,
                routeStatus: _routeStatus,
                routeMessage: _routeMessage,
                routePoints: _routePoints,
                rank: _rank,""",
    "pass route data to expanded review",
)
overlay_edit(
    "import 'package:flutter/material.dart';",
    """import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:neshan_maps_flutter/map.dart';""",
    "import Neshan map widget",
)

overlay_edit(
    "  final double? distanceKm;\n  final TripRank? rank;",
    """  final double? distanceKm;
  final double? pickupEtaMinutes;
  final String? routeStatus;
  final String? routeMessage;
  final List<List<double>> routePoints;
  final TripRank? rank;""",
    "expanded review route fields",
)
overlay_edit(
    "    required this.etaMinutes, required this.distanceKm, required this.rank,",
    """    required this.etaMinutes, required this.distanceKm,
    required this.pickupEtaMinutes, required this.routeStatus,
    required this.routeMessage, required this.routePoints, required this.rank,""",
    "expanded review route constructor",
)
overlay_edit(
    """              _ProfitabilityBubble(
                destination: destination, fare: fare, etaMinutes: etaMinutes,
                distanceKm: distanceKm, rank: rank, hourlyGoal: hourlyGoal,
                insightsActive: insightsActive, insightBestHour: insightBestHour,
                insightBestArea: insightBestArea, onReject: onReject,
              ),
              const SizedBox(height: 12),
              _CheckLine(label: 'مبدأ سفارش', complete: origin != null),""",
    """              _ProfitabilityBubble(
                destination: destination, fare: fare, etaMinutes: etaMinutes,
                distanceKm: distanceKm, rank: rank, hourlyGoal: hourlyGoal,
                insightsActive: insightsActive, insightBestHour: insightBestHour,
                insightBestArea: insightBestArea, onReject: onReject,
              ),
              const SizedBox(height: 12),
              _OrderMiniMap(routePoints: routePoints, routeStatus: routeStatus),
              if (pickupEtaMinutes != null) ...[
                const SizedBox(height: 6),
                Text('زمان رسیدن به مبدأ: ' + pickupEtaMinutes!.round().toString() + ' دقیقه',
                    style: const TextStyle(color: Colors.white70, fontSize: 11)),
              ],
              if (routeMessage != null) ...[
                const SizedBox(height: 6),
                Text(routeMessage!, style: const TextStyle(color: Colors.white54, fontSize: 10, height: 1.4)),
              ],
              const SizedBox(height: 12),
              _CheckLine(label: 'مبدأ سفارش', complete: origin != null),""",
    "show route mini-map and route status",
)

mini_map = r"""
class _OrderMiniMap extends StatefulWidget {
  final List<List<double>> routePoints;
  final String? routeStatus;
  const _OrderMiniMap({required this.routePoints, required this.routeStatus});

  @override
  State<_OrderMiniMap> createState() => _OrderMiniMapState();
}

class _OrderMiniMapState extends State<_OrderMiniMap> {
  static const _mapKey = String.fromEnvironment('NESHAN_WEB_MAP_KEY');
  final NeshanMapController _controller = NeshanMapController();
  bool _lineAdded = false;

  List<LatLng> get _points => widget.routePoints
      .where((point) => point.length >= 2)
      .map((point) => LatLng(point[0], point[1]))
      .toList();

  @override
  void didUpdateWidget(covariant _OrderMiniMap oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.routePoints != widget.routePoints) _lineAdded = false;
  }

  Future<void> _drawRoute() async {
    if (_lineAdded || _points.length < 2) return;
    try {
      await _controller.ready;
      if (!mounted || _lineAdded) return;
      _controller.addPolyline(
        NeshanPolyline(
          id: 'withmate-offer-route',
          coordinates: _points,
          color: const Color(0xFF00BAA9),
          width: 5,
        ),
      );
      _lineAdded = true;
    } catch (_) {
      // The order details remain usable if the native map view is unavailable.
    }
  }

  @override
  Widget build(BuildContext context) {
    final points = _points;
    if (points.length < 2 || _mapKey.isEmpty) {
      return Container(
        height: 118,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: Colors.white.withOpacity(0.06),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: Colors.white12),
        ),
        child: Text(
          _mapKey.isEmpty
              ? 'کلید نقشه نشان تنظیم نشده است'
              : 'نقشه مسیر پس از دریافت مختصات نمایش داده می‌شود',
          style: const TextStyle(color: Colors.white54, fontSize: 11),
        ),
      );
    }

    final origin = points.first;
    final destination = points.last;
    final center = LatLng(
      (origin.latitude + destination.latitude) / 2,
      (origin.longitude + destination.longitude) / 2,
    );
    WidgetsBinding.instance.addPostFrameCallback((_) => _drawRoute());

    return ClipRRect(
      borderRadius: BorderRadius.circular(14),
      child: SizedBox(
        height: 150,
        child: NeshanMap(
          mapKey: _mapKey,
          controller: _controller,
          config: NeshanMapConfig(initialCenter: center, initialZoom: 12),
          markers: [
            NeshanMarker(id: 'offer-origin', position: origin),
            NeshanMarker(id: 'offer-destination', position: destination),
          ],
        ),
      ),
    );
  }
}

"""
overlay_edit("class _CheckLine extends StatelessWidget {",
    mini_map + "class _CheckLine extends StatelessWidget {",
    "insert Neshan mini-map widget")


overlay_edit(
    """  double? _parseNumber(String? raw) {
    if (raw == null) return null;
    final digitsOnly = raw.replaceAll(RegExp(r'[^0-9.]'), '');
    if (digitsOnly.isEmpty) return null;
    return double.tryParse(digitsOnly);
  }""",
    """  double? _parseNumber(String? raw) {
    if (raw == null) return null;
    const fa = '۰۱۲۳۴۵۶۷۸۹';
    const ar = '٠١٢٣٤٥٦٧٨٩';
    var normalized = raw;
    for (var i = 0; i < 10; i++) {
      normalized = normalized.replaceAll(fa[i], '$i').replaceAll(ar[i], '$i');
    }
    normalized = normalized
        .replaceAll('٬', '')
        .replaceAll(',', '')
        .replaceAll('،', '')
        .replaceAll('٫', '.');
    final digitsOnly = normalized.replaceAll(RegExp(r'[^0-9.]'), '');
    if (digitsOnly.isEmpty || '.'.allMatches(digitsOnly).length > 1) return null;
    return double.tryParse(digitsOnly);
  }""",
    "parse Persian and Arabic digits in overlay values",
)

overlay_edit(
    """    final ratio = hasData && hasRouteEstimate ? (fare! / (hourlyGoal / 60 * etaMinutes!)) : 0.0;
    final isGood = hasData && hasRouteEstimate && ratio >= 1.0;""",
    """    final ratio = hasData && hasRouteEstimate ? (fare! / (hourlyGoal / 60 * etaMinutes!)) : 0.0;
    final isGood = rank != null
        ? (rank == TripRank.diamond || rank == TripRank.gold)
        : hasData && hasRouteEstimate && ratio >= 1.0;""",
    "use final buffered rank for the accept/reject recommendation",
)

overlay_edit(
    """                  rank != null
                      ? rank!.label(t.isFa)
                      : (hasData ? (hasRouteEstimate ? (isGood ? t.overlayWorthIt : t.overlayNotWorthIt) : t.overlayWaitingForRoute) : t.appName),""",
    """                  rank != null
                      ? (isGood ? t.overlayWorthIt : t.overlayNotWorthIt)
                      : (hasData ? (hasRouteEstimate ? (isGood ? t.overlayWorthIt : t.overlayNotWorthIt) : t.overlayWaitingForRoute) : t.appName),""",
    "show explicit accept-or-reject wording",
)
overlay_edit(
    """            Text('${t.overlayFareLabel} ${fare!.toInt()} ${t.toman}',
                style: const TextStyle(color: Colors.white70, fontSize: 11)),""",
    """            Text('${t.overlayFareLabel} ${fare!.toInt()} ${t.toman}',
                style: const TextStyle(color: Colors.white70, fontSize: 11)),
            if (rank != null)
              Text('رتبه: ' + rank!.label(t.isFa),
                  style: const TextStyle(color: Colors.white54, fontSize: 10)),""",
    "show medal rank below recommendation",
)

overlay_path.write_text(overlay, encoding="utf-8")
print("WithMate direct-offer analysis and mini-map patch applied.")
