from pathlib import Path
import sys
import re
from multi_stop_location_guard import patch_route_center

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

def replace_once(source, old, new, label):
    if new in source:
        return source
    if old not in source:
        raise SystemExit("Patch anchor not found: " + label)
    return source.replace(old, new, 1)

# Explicit route labels are split; ordinary street names are kept intact.
parser = r"""class TripStopParser {
  static List<String> parse(String? raw) {
    if (raw == null || raw.trim().isEmpty) return const [];
    final normalized = raw
        .replaceAll(RegExp(r'مسیر\s*[0-9۰-۹٠-٩]+\s*[:：،-]?'), '\n')
        .replaceAll('؛', '\n')
        .replaceAll(';', '\n')
        .replaceAll('→', '\n')
        .replaceAll('←', '\n')
        .replaceAll('\r', '\n');
    final seen = <String>{};
    final result = <String>[];
    for (final part in normalized.split('\n')) {
      final value = part.trim().replaceAll(RegExp(r'^[،,:：\-\s]+|[،,:：\-\s]+$'), '');
      if (value.isEmpty) continue;
      if (seen.add(value)) result.add(value);
    }
    return result;
  }
}
"""
service = root / "lib/services/trip_stop_parser.dart"
service.parent.mkdir(parents=True, exist_ok=True)
if not service.exists():
    service.write_text(parser, encoding="utf-8")
elif "class TripStopParser" not in service.read_text(encoding="utf-8"):
    raise SystemExit("Unexpected trip_stop_parser.dart")

test = """import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/trip_stop_parser.dart';

void main() {
  group('TripStopParser', () {
    test('parses labelled Persian stops in order', () {
      expect(TripStopParser.parse('مسیر ۱: آزادی\\nمسیر ۲: ونک'), ['آزادی', 'ونک']);
    });
    test('keeps one destination', () {
      expect(TripStopParser.parse('خیابان ولیعصر'), ['خیابان ولیعصر']);
    });
    test('removes duplicates and empty values', () {
      expect(TripStopParser.parse('مسیر ۱: ونک؛ مسیر ۲: ونک'), ['ونک']);
    });
    test('handles empty input', () {
      expect(TripStopParser.parse(null), isEmpty);
      expect(TripStopParser.parse(' '), isEmpty);
    });
  });
}
"""
test_file = root / "test/trip_stop_parser_test.dart"
test_file.parent.mkdir(parents=True, exist_ok=True)
test_file.write_text(test, encoding="utf-8")

offer_draft = r"""import 'trip_stop_parser.dart';

class OfferDraft {
  final String? package;
  final String? origin;
  final List<String> destinations;
  final String? fare;
  const OfferDraft({this.package, this.origin, this.destinations = const [], this.fare});
  factory OfferDraft.empty() => const OfferDraft();

  OfferDraft merge(Map<String, dynamic> data) {
    final rawStops = data['destinations'];
    final incoming = rawStops is List
        ? rawStops.whereType<String>().toList()
        : TripStopParser.parse(data['destination'] as String?);
    final unique = <String>[];
    for (final stop in incoming) {
      final value = stop.trim();
      if (value.isNotEmpty && !unique.contains(value)) unique.add(value);
    }
    return OfferDraft(
      package: _text(data['package']) ?? package,
      origin: _text(data['origin']) ?? origin,
      destinations: unique.isNotEmpty ? unique : destinations,
      fare: _text(data['fare']) ?? fare,
    );
  }

  String? get destinationText => destinations.isEmpty ? null : destinations.join(' ← ');
  bool get isComplete => _text(origin) != null && destinations.isNotEmpty && _text(fare) != null;
  static String? _text(Object? value) {
    if (value is! String || value.trim().isEmpty) return null;
    return value.trim();
  }
}
"""
(root / "lib/services/offer_draft.dart").write_text(offer_draft, encoding="utf-8")

offer_draft_test = """import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/offer_draft.dart';

void main() {
  group('OfferDraft', () {
    test('preserves selected origin while stops and fare arrive later', () {
      var draft = OfferDraft.empty().merge({'package': 'courier.app', 'origin': 'مبدأ سفارش'});
      draft = draft.merge({'destinations': ['مقصد اول', 'مقصد دوم']});
      draft = draft.merge({'fare': '۲۵۰۰۰۰'});
      expect(draft.origin, 'مبدأ سفارش');
      expect(draft.destinations, ['مقصد اول', 'مقصد دوم']);
      expect(draft.destinationText, 'مقصد اول ← مقصد دوم');
      expect(draft.isComplete, isTrue);
    });
    test('empty later values do not erase selected origin or stops', () {
      final draft = OfferDraft.empty().merge({'origin': 'مبدأ'})
          .merge({'destinations': ['الف', 'ب']})
          .merge({'origin': '', 'destinations': [], 'fare': '100000'});
      expect(draft.origin, 'مبدأ');
      expect(draft.destinations, ['الف', 'ب']);
      expect(draft.isComplete, isTrue);
    });
    test('reconstructs destinations from combined label', () {
      final draft = OfferDraft.empty().merge({
        'origin': 'مبدأ', 'destination': 'الف ← ب', 'fare': '100000',
      });
      expect(draft.destinations, ['الف', 'ب']);
      expect(draft.isComplete, isTrue);
    });
  });
}
"""
(root / "test/offer_draft_test.dart").write_text(offer_draft_test, encoding="utf-8")

ordering_service = r"""class DestinationCandidate {
  final String name;
  final double latitude;
  final double longitude;
  final double distanceFromOriginMeters;
  final int originalIndex;

  const DestinationCandidate({
    required this.name,
    required this.latitude,
    required this.longitude,
    required this.distanceFromOriginMeters,
    required this.originalIndex,
  });
}

class DestinationOrderingService {
  /// Orders stops by their real road-route distance from the order origin.
  /// Ties preserve the source order to make the result deterministic.
  static List<DestinationCandidate> farthestFirst(
    Iterable<DestinationCandidate> destinations,
  ) {
    final ordered = destinations.toList();
    ordered.sort((a, b) {
      final byDistance = b.distanceFromOriginMeters.compareTo(a.distanceFromOriginMeters);
      return byDistance != 0 ? byDistance : a.originalIndex.compareTo(b.originalIndex);
    });
    return List<DestinationCandidate>.unmodifiable(ordered);
  }
}
"""
service_file = root / "lib/services/destination_ordering_service.dart"
service_file.parent.mkdir(parents=True, exist_ok=True)
service_file.write_text(ordering_service, encoding="utf-8")

ordering_test = """import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/destination_ordering_service.dart';

void main() {
  group('DestinationOrderingService', () {
    test('orders destinations by actual route distance, farthest first', () {
      const destinations = [
        DestinationCandidate(name: 'near', latitude: 35.6902, longitude: 51.3890,
          distanceFromOriginMeters: 1100, originalIndex: 0),
        DestinationCandidate(name: 'far', latitude: 35.7392, longitude: 51.3890,
          distanceFromOriginMeters: 9500, originalIndex: 1),
        DestinationCandidate(name: 'middle', latitude: 35.7092, longitude: 51.3890,
          distanceFromOriginMeters: 4200, originalIndex: 2),
      ];

      final ordered = DestinationOrderingService.farthestFirst(destinations);

      expect(ordered.map((item) => item.name).toList(), ['far', 'middle', 'near']);
    });

    test('keeps original order when route distances are equal', () {
      const destinations = [
        DestinationCandidate(name: 'first', latitude: 0, longitude: 0,
          distanceFromOriginMeters: 1000, originalIndex: 0),
        DestinationCandidate(name: 'second', latitude: 0, longitude: 0,
          distanceFromOriginMeters: 1000, originalIndex: 1),
      ];

      final ordered = DestinationOrderingService.farthestFirst(destinations);

      expect(ordered.map((item) => item.name).toList(), ['first', 'second']);
    });

    test('returns an empty list for no destinations', () {
      expect(DestinationOrderingService.farthestFirst(const []), isEmpty);
    });
  });
}
"""
(root / "test/destination_ordering_service_test.dart").write_text(ordering_test, encoding="utf-8")

template_file = root / "lib/services/template_learning_service.dart"
template = template_file.read_text(encoding="utf-8")
template = replace_once(template,
"""    return {
      'origin': closestTo(template.originXRatio, template.originYRatio),
      'destination': closestTo(template.destinationXRatio, template.destinationYRatio),
      'fare': closestTo(template.fareXRatio, template.fareYRatio),
    };""",
"""    final routeBlocks = blocks.where((block) =>
        RegExp(r'مسیر\\s*[0-9۰-۹٠-٩]+').hasMatch(block.text)).toList()
      ..sort((a, b) => a.top.compareTo(b.top));
    final destinationText = routeBlocks.length > 1
        ? routeBlocks.map((block) => block.text.trim()).join('\\n')
        : closestTo(template.destinationXRatio, template.destinationYRatio);
    return {
      'origin': closestTo(template.originXRatio, template.originYRatio),
      'destination': destinationText,
      'fare': closestTo(template.fareXRatio, template.fareYRatio),
    };""",
"extract every labelled route stop from learned app")
template_file.write_text(template, encoding="utf-8")

main_file = root / "lib/main.dart"
main = main_file.read_text(encoding="utf-8")
if "services/trip_stop_parser.dart" not in main:
    import_anchor = "import 'services/trip_session_service.dart';"
    if import_anchor not in main:
        raise SystemExit("TripSessionService import anchor missing")
    main = main.replace(import_anchor, import_anchor + "\nimport 'services/trip_stop_parser.dart';", 1)
if "services/destination_ordering_service.dart" not in main:
    main = main.replace(
        "import 'services/trip_stop_parser.dart';",
        "import 'services/trip_stop_parser.dart';\nimport 'services/destination_ordering_service.dart';",
        1,
    )

if "services/offer_draft.dart" not in main:
    main = main.replace(
        "import 'services/destination_ordering_service.dart';",
        "import 'services/destination_ordering_service.dart';\nimport 'services/offer_draft.dart';",
        1,
    )

main = main.replace(
"""      await _processOffer(
        appPackage: appPackage,
        origin: result['origin'],
        destination: result['destination'],
        fare: result['fare'],
      );""",
"""      await _processOffer(
        appPackage: appPackage,
        origin: result['origin'],
        destination: result['destination'],
        destinations: TripStopParser.parse(result['destination']),
        fare: result['fare'],
      );""", 1)
main = main.replace(
"""          destination: data['destination'] as String?,
          fare: data['fare'] as String?,""",
"""          destination: data['destination'] as String?,
          destinations: (data['destinations'] as List?)?.whereType<String>().toList(),
          fare: data['fare'] as String?,""", 1)

confirmed_pattern = r"(?m)^[ \t]*case 'confirmedOffer':[ \t]*\n[ \t]*_processOffer\((?:.|\n)*?\);[ \t]*\n[ \t]*break;"
confirmed_replacement = """      case 'offerDraft':
        _pendingOfferDraft = (_pendingOfferDraft ?? OfferDraft.empty())
            .merge(Map<String, dynamic>.from(data as Map));
        break;
      case 'confirmedOffer':
        final draft = (_pendingOfferDraft ?? OfferDraft.empty())
            .merge(Map<String, dynamic>.from(data as Map));
        _pendingOfferDraft = null;
        _processOffer(
          appPackage: draft.package ?? 'unknown',
          origin: draft.origin,
          destination: draft.destinationText,
          destinations: draft.destinations,
          fare: draft.fare,
        ).catchError((Object error, StackTrace stackTrace) {
          debugPrint('WithMate confirmed offer pipeline failed: $error');
          debugPrintStack(stackTrace: stackTrace);
          FlutterOverlayWindow.shareData({
            'type': 'tripFields',
            'origin': draft.origin,
            'destination': draft.destinationText,
            'destinations': draft.destinations,
            'fare': draft.fare,
            'routeStatus': 'failed',
            'routeMessage': 'پردازش سفارش با خطا متوقف شد؛ لطفاً دوباره تلاش کنید.',
          });
        });
        break;"""
if not re.search(confirmed_pattern, main):
    raise SystemExit("Confirmed offer switch case not found for safe draft merge")
main = re.sub(confirmed_pattern, lambda _: confirmed_replacement, main, count=1)

start = main.find("Future<void> _processOffer({")
end = main.find("\nclass WithMateApp", start)
if start < 0 or end < 0:
    raise SystemExit("Offer pipeline anchors missing")

process = patch_route_center(r"""Future<void> _processOffer({
  required String appPackage,
  required String? origin,
  required String? destination,
  List<String>? destinations,
  required String? fare,
}) async {
  final stops = (destinations ?? TripStopParser.parse(destination))
      .map((v) => v.trim()).where((v) => v.isNotEmpty).toSet().toList();
  if (origin == null || origin.trim().isEmpty || stops.isEmpty || fare == null) {
    await FlutterOverlayWindow.shareData({
      'type': 'tripFields', 'origin': origin, 'destination': destination,
      'destinations': stops, 'fare': fare, 'routeStatus': 'invalid',
      'routeMessage': 'اطلاعات مبدأ، مقصد یا کرایه کامل دریافت نشد.',
    });
    return;
  }
  final label = stops.join(' ← ');
  final fingerprint = appPackage + '|' + origin.trim() + '|' + stops.join('|') + '|' + fare.trim();
  final now = DateTime.now();
  if (_lastOfferFingerprint == fingerprint && _lastOfferProcessedAt != null &&
      now.difference(_lastOfferProcessedAt!) < const Duration(seconds: 20)) return;
  _lastOfferFingerprint = fingerprint;
  _lastOfferProcessedAt = now;
  final generation = ++_offerGeneration;
  TripSessionService.instance.beginDirectOffer(originText: origin, fareText: fare);

  // The bubble is updated before geocoding or routing begins.
  await FlutterOverlayWindow.shareData({
    'type': 'tripFields', 'origin': origin, 'destination': label,
    'destinations': stops, 'fare': fare, 'routeStatus': 'calculating',
    'routeMessage': 'در حال بررسی مقصدها و محاسبه مسیر...',
  });

  Map<String, dynamic> routeInfo;
  try {
    routeInfo = await _resolveRoute(origin, stops).timeout(Duration(seconds: 30 + stops.length * 12));
  } catch (error, stackTrace) {
    debugPrint('WithMate route timeout/error: $error');
    debugPrintStack(stackTrace: stackTrace);
    routeInfo = {'routeStatus': 'failed', 'routeMessage': 'دریافت مسیر کامل نشد؛ اتصال و سرویس نشان را بررسی کنید.'};
  }
  if (generation != _offerGeneration) return;
  final orderedDestinationTexts = (routeInfo['orderedDestinations'] as List?)
      ?.whereType<String>().toList() ?? stops;
  final orderedLabel = orderedDestinationTexts.join(' ← ');
  await FlutterOverlayWindow.shareData({
    'type': 'tripFields', 'origin': origin, 'destination': orderedLabel,
    'destinations': orderedDestinationTexts, 'fare': fare, ...routeInfo,
  });
  if (routeInfo['routeStatus'] != 'ready') return;
  final goal = TripSessionService.instance.hourlyGoalProvider();
  if (goal <= 0 || !goal.isFinite) {
    await FlutterOverlayWindow.shareData({
      'type': 'tripFields', 'origin': origin, 'destination': orderedLabel,
      'destinations': orderedDestinationTexts, 'fare': fare, ...routeInfo,
      'routeStatus': 'partial',
      'routeMessage': 'برای تحلیل اقتصادی، هدف درآمد ساعتی را در تنظیمات مشخص کنید.',
    });
    return;
  }
  final pickupMinutes = (routeInfo['pickupEtaMinutes'] as num?)?.toDouble();
  final deliveryMinutes = (routeInfo['deliveryEtaMinutes'] as num?)?.toDouble();
  final pickupKm = (routeInfo['pickupDistanceKm'] as num?)?.toDouble();
  final deliveryKm = (routeInfo['deliveryDistanceKm'] as num?)?.toDouble();
  if (pickupMinutes == null || deliveryMinutes == null || pickupKm == null || deliveryKm == null) return;
  if (generation != _offerGeneration) return;
  try {
    await TripSessionService.instance.rankDirectOffer(
      originText: origin, destinationText: orderedLabel, fareText: fare,
      pickupMinutes: pickupMinutes, pickupDistanceKm: pickupKm,
      deliveryMinutes: deliveryMinutes, deliveryDistanceKm: deliveryKm,
    );
  } catch (error, stackTrace) {
    debugPrint('WithMate direct offer ranking failed: $error');
    debugPrintStack(stackTrace: stackTrace);
    await FlutterOverlayWindow.shareData({
      'type': 'tripFields',
      'origin': origin,
      'destination': orderedLabel,
      'destinations': orderedDestinationTexts,
      'fare': fare,
      ...routeInfo,
      'routeStatus': 'failed',
      'routeMessage': 'محاسبه اقتصادی سفارش با خطا متوقف شد؛ اطلاعات مسیر ذخیره شده است.',
    });
  }
}

/// Resolve every stop in the given order and request each real Neshan leg.
/// A failed leg invalidates the complete route; no destination is dropped.
Future<Map<String, dynamic>> _resolveRoute(String? originText, List<String> destinationTexts) async {
  if (originText == null || destinationTexts.isEmpty) {
    return {'routeStatus': 'invalid', 'routeMessage': 'مبدأ یا فهرست مقصدها خالی است.'};
  }
  if (NeshanConfig.apiKey.isEmpty) {
    return {'routeStatus': 'failed', 'routeMessage': 'کلید سرویس مسیریابی نشان تنظیم نشده است.'};
  }
  final live = await LocationService.getCurrentPositionIfPermitted();
  final rider = live != null ? GeoPoint(live.latitude, live.longitude) : AppSettingsService.lastKnownLocation();
  final center = rider ?? AppSettingsService.manualCityCoords() ?? const GeoPoint(35.6892, 51.3890);
  try {
    final originResults = await NeshanService.search(originText,
      centerLat: center.latitude, centerLng: center.longitude).timeout(const Duration(seconds: 8));
    if (originResults.isEmpty) {
      return {'routeStatus': 'failed', 'routeMessage': 'مبدأ سفارش در نشان پیدا نشد.'};
    }
    final originLoc = originResults.first['location'] as Map<String, dynamic>?;
    if (originLoc == null || originLoc['x'] is! num || originLoc['y'] is! num) {
      return {'routeStatus': 'failed', 'routeMessage': 'مختصات معتبر مبدأ دریافت نشد.'};
    }
    final originPoint = GeoPoint((originLoc['y'] as num).toDouble(), (originLoc['x'] as num).toDouble());
    final searches = await Future.wait(destinationTexts.map((text) =>
      NeshanService.search(text, centerLat: originPoint.latitude, centerLng: originPoint.longitude)
        .timeout(const Duration(seconds: 8))));
    final pickupFuture = rider == null ? Future<NeshanRoute?>.value(null) :
      NeshanService.getRoute(originLat: rider.latitude, originLng: rider.longitude,
        destLat: originPoint.latitude, destLng: originPoint.longitude)
        .timeout(const Duration(seconds: 10));

    // Geocode every stop first. A missing stop invalidates the complete route.
    final destinationPoints = <GeoPoint>[];
    for (var i = 0; i < searches.length; i++) {
      if (searches[i].isEmpty) {
        return {'routeStatus': 'failed', 'routeMessage': 'مقصد ' + (i + 1).toString() + ' در نشان پیدا نشد.'};
      }
      final loc = searches[i].first['location'] as Map<String, dynamic>?;
      if (loc == null || loc['x'] is! num || loc['y'] is! num) {
        return {'routeStatus': 'failed', 'routeMessage': 'مختصات مقصد ' + (i + 1).toString() + ' معتبر نیست.'};
      }
      destinationPoints.add(GeoPoint((loc['y'] as num).toDouble(), (loc['x'] as num).toDouble()));
    }

    // Persist selected origin and geocoded stops before any route API calls.
    // A later routing failure must not erase the user's confirmed selections.
    await AppSettingsService.setCurrentTripStops(
      originLat: originPoint.latitude,
      originLng: originPoint.longitude,
      stops: destinationPoints.asMap().entries.map((entry) => {
        'order': entry.key + 1,
        'name': destinationTexts[entry.key],
        'lat': entry.value.latitude,
        'lng': entry.value.longitude,
        'distanceFromOriginKm': 0.0,
      }).toList(),
    );

    // Rank all origin-to-stop road distances concurrently; reuse the first leg.
    final rankingResults = await Future.wait(destinationPoints.map((point) =>
      NeshanService.getRoute(
        originLat: originPoint.latitude, originLng: originPoint.longitude,
        destLat: point.latitude, destLng: point.longitude,
      ).timeout(const Duration(seconds: 10))));
    final candidates = <DestinationCandidate>[];
    final rankingRoutes = <int, NeshanRoute>{};
    for (var i = 0; i < rankingResults.length; i++) {
      final directRoute = rankingResults[i];
      if (directRoute == null || directRoute.distanceMeters <= 0 ||
          directRoute.durationSeconds <= 0 || directRoute.polylinePoints.length < 2) {
        return {'routeStatus': 'failed', 'routeMessage': 'فاصله واقعی مقصد ' + (i + 1).toString() + ' از مبدأ در نشان محاسبه نشد.'};
      }
      rankingRoutes[i] = directRoute;
      candidates.add(DestinationCandidate(
        name: destinationTexts[i],
        latitude: destinationPoints[i].latitude,
        longitude: destinationPoints[i].longitude,
        distanceFromOriginMeters: directRoute.distanceMeters,
        originalIndex: i,
      ));
    }
    final orderedDestinations = DestinationOrderingService.farthestFirst(candidates);
    final orderedDestinationTexts = orderedDestinations.map((item) => item.name).toList();
    final stops = orderedDestinations.map((item) => GeoPoint(item.latitude, item.longitude)).toList();
    final stopDetails = orderedDestinations.asMap().entries.map((entry) => {
      'order': entry.key + 1,
      'name': entry.value.name,
      'lat': entry.value.latitude,
      'lng': entry.value.longitude,
      'distanceFromOriginKm': entry.value.distanceFromOriginMeters / 1000,
    }).toList();

    final legs = <NeshanRoute>[];
    var from = originPoint;
    for (var i = 0; i < stops.length; i++) {
      final to = stops[i];
      final leg = i == 0
          ? rankingRoutes[orderedDestinations[i].originalIndex]
          : await NeshanService.getRoute(originLat: from.latitude, originLng: from.longitude,
              destLat: to.latitude, destLng: to.longitude).timeout(const Duration(seconds: 10));
      if (leg == null || leg.durationSeconds <= 0 || leg.distanceMeters <= 0 ||
          leg.polylinePoints.length < 2) {
        return {'routeStatus': 'failed', 'routeMessage': 'مسیریابی توقف ' + (i + 1).toString() + ' ناموفق بود؛ همه مقصدها حفظ شدند.'};
      }
      legs.add(leg);
      from = to;
    }
    final pickup = await pickupFuture;
    final points = <List<double>>[];
    for (final leg in legs) {
      for (final point in leg.polylinePoints) {
        if (point.length < 2) continue;
        if (points.isNotEmpty && points.last[0] == point[0] && points.last[1] == point[1]) continue;
        points.add(point);
      }
    }
    final seconds = legs.fold<double>(0, (sum, leg) => sum + leg.durationSeconds);
    final meters = legs.fold<double>(0, (sum, leg) => sum + leg.distanceMeters);
    final pickupMinutes = pickup != null && pickup.durationSeconds > 0 ? pickup.durationSeconds / 60 : null;
    final pickupKm = pickup != null && pickup.distanceMeters > 0 ? pickup.distanceMeters / 1000 : null;
    final last = stops.last;
    await AppSettingsService.setCurrentTripDestination(
      destinationText: orderedDestinationTexts.last, lat: last.latitude, lng: last.longitude);
    return {
      'routeStatus': pickupMinutes != null && pickupKm != null ? 'ready' : 'partial',
      'deliveryRouteReady': points.length >= 2,
      'pickupLocationReady': pickupMinutes != null && pickupKm != null,
      'routeMessage': pickupMinutes != null && pickupKm != null
          ? 'مسیر همه مقصدها محاسبه شد و بر اساس فاصله واقعی مرتب شدند.'
          : 'مسیر همه مقصدها ذخیره و برای نمایش روی نقشه آماده است؛ برای محاسبه زمان رسیدن پیک، دسترسی موقعیت مکانی را فعال کنید.',
      'pickupEtaMinutes': pickupMinutes, 'pickupDistanceKm': pickupKm,
      'deliveryEtaMinutes': seconds / 60, 'deliveryDistanceKm': meters / 1000,
      'etaMinutes': pickupMinutes == null ? null : pickupMinutes + seconds / 60,
      'distanceKm': pickupKm == null ? null : pickupKm + meters / 1000,
      'routePoints': points,
      'routeStopPoints': <List<double>>[
        [originPoint.latitude, originPoint.longitude],
        ...stops.map((p) => [p.latitude, p.longitude]),
      ],
      'orderedDestinations': orderedDestinationTexts,
      'destinationStops': stopDetails,
      'destinationLat': last.latitude, 'destinationLng': last.longitude,
    };
  } catch (error, stackTrace) {
    debugPrint('WithMate multi-stop routing failed: $error');
    debugPrintStack(stackTrace: stackTrace);
    return {'routeStatus': 'failed', 'routeMessage': 'خطا در سرویس نشان؛ تحلیل مسیر کامل نشد.'};
  }
}
""")
main = main[:start] + process + main[end:]
if "OfferDraft? _pendingOfferDraft;" not in main:
    main = main.replace("\nclass WithMateApp", "\nOfferDraft? _pendingOfferDraft;\n\nclass WithMateApp", 1)
main_file.write_text(main, encoding="utf-8")

overlay_file = root / "lib/overlay/profitability_overlay.dart"
overlay = overlay_file.read_text(encoding="utf-8")
overlay = replace_once(overlay,
    "  final Map<String, String> _selectedOfferFields = {};",
    "  final Map<String, String> _selectedOfferFields = {};\n  final List<String> _selectedDestinations = [];",
    "selected stop state")
overlay = replace_once(overlay,
    "          _selectedOfferFields.clear();",
    "          _selectedOfferFields.clear();\n          _selectedDestinations.clear();",
    "reset selected stops")
overlay = replace_once(overlay,
    "                onConfirmTap: _confirmTap,\n                onClose: _closeAnalysis,",
    "                onConfirmTap: _confirmTap,\n                selectedDestinations: _selectedDestinations,\n                onContinueDestinationSelection: _continueDestinationSelection,\n                onClose: _closeAnalysis,",
    "expanded review confirmation callbacks")
overlay = replace_once(overlay,
    "  final Future<void> Function(ExtractedTextBlock, Size) onConfirmTap;",
    "  final Future<void> Function(ExtractedTextBlock, Size) onConfirmTap;\n  final List<String> selectedDestinations;\n  final VoidCallback onContinueDestinationSelection;",
    "expanded review multi-select fields")
overlay = replace_once(overlay,
    "    required this.onConfirmTap, required this.onClose, required this.onReject,",
    "    required this.onConfirmTap, required this.selectedDestinations,\n    required this.onContinueDestinationSelection, required this.onClose, required this.onReject,",
    "expanded review multi-select constructor")
overlay = replace_once(overlay,
    "_ConfirmationPanel(blocks: blocks!, activeField: activeField, onTap: onConfirmTap)",
    "_ConfirmationPanel(blocks: blocks!, activeField: activeField, onTap: onConfirmTap,\n                selectedDestinations: selectedDestinations, onContinue: onContinueDestinationSelection)",
    "wire multi-select to confirmation panel")

confirm_start = overlay.find("  Future<void> _confirmTap(")
confirm_end = overlay.find("  /// Reason is one of:", confirm_start)
if confirm_start < 0 or confirm_end < 0:
    raise SystemExit("Overlay confirmation method bounds not found")
new_confirm = r"""  Future<void> _confirmTap(ExtractedTextBlock block, Size screenSize) async {
    final value = block.text.trim();
    if (value.isEmpty) return;
    final field = _confirmField;
    final package = _confirmPackage ?? 'unknown';
    final xRatio = (block.left + block.right) / 2 / screenSize.width;
    final yRatio = (block.top + block.bottom) / 2 / screenSize.height;
    final shouldLearn = field != 'destination' || _selectedDestinations.isEmpty;

    if (field == 'origin') {
      _selectedOfferFields['origin'] = value;
      setState(() => _confirmField = 'destination');
      await FlutterOverlayWindow.shareData({
        'type': 'offerDraft', 'package': package, 'origin': value,
        'destinations': _selectedDestinations,
      });
    } else if (field == 'destination') {
      setState(() {
        if (!_selectedDestinations.contains(value)) _selectedDestinations.add(value);
      });
      await FlutterOverlayWindow.shareData({
        'type': 'offerDraft', 'package': package,
        'origin': _selectedOfferFields['origin'],
        'destinations': List<String>.from(_selectedDestinations),
      });
    } else {
      _selectedOfferFields['fare'] = value;
      final stops = List<String>.from(_selectedDestinations);
      final payload = {
        'package': package,
        'origin': _selectedOfferFields['origin'],
        'destination': stops.join(' ← '),
        'destinations': stops,
        'fare': value,
      };
      await FlutterOverlayWindow.shareData({'type': 'offerDraft', ...payload});
      await FlutterOverlayWindow.shareData({'type': 'confirmedOffer', ...payload});
      setState(() {
        _destination = stops.join(' ← ');
        _fare = _parseNumber(value);
        _etaMinutes = null;
        _distanceKm = null;
        _rank = null;
        _confirmPackage = null;
        _confirmBlocks = null;
      });
      _setMode(OverlayPanelMode.analysis);
    }

    if (shouldLearn && _confirmPackage != null) {
      try {
        await _templateLearning.confirmField(
          appPackage: _confirmPackage!, fieldType: field,
          xRatio: xRatio, yRatio: yRatio,
        );
        await FlutterOverlayWindow.shareData({
          'type': 'templateFieldConfirmed', 'package': package,
          'fieldType': field, 'xRatio': xRatio, 'yRatio': yRatio,
        });
      } catch (error, stackTrace) {
        debugPrint('WithMate template learning skipped: $error');
        debugPrintStack(stackTrace: stackTrace);
      }
    }
  }

  void _continueDestinationSelection() {
    final origin = _selectedOfferFields['origin']?.trim();
    if (origin == null || origin.isEmpty || _selectedDestinations.isEmpty) {
      setState(() => _confirmField = origin == null || origin.isEmpty ? 'origin' : 'destination');
      return;
    }
    setState(() {
      _selectedOfferFields['destination'] = _selectedDestinations.join(' ← ');
      _confirmField = 'fare';
    });
    FlutterOverlayWindow.shareData({
      'type': 'offerDraft', 'package': _confirmPackage ?? 'unknown',
      'origin': origin, 'destinations': List<String>.from(_selectedDestinations),
    });
  }

"""
overlay = overlay[:confirm_start] + new_confirm + overlay[confirm_end:]

overlay = replace_once(overlay,
"""  final Future<void> Function(ExtractedTextBlock block, Size screenSize) onTap;

  const _ConfirmationPanel({required this.blocks, required this.activeField, required this.onTap});""",
"""  final Future<void> Function(ExtractedTextBlock block, Size screenSize) onTap;
  final List<String> selectedDestinations;
  final VoidCallback onContinue;

  const _ConfirmationPanel({
    required this.blocks, required this.activeField, required this.onTap,
    required this.selectedDestinations, required this.onContinue,
  });""",
"confirmation panel properties")

panel_tail = """          ),
        ],
      ),
    );
  }
}"""
panel_tail_new = """          ),
          if (activeField == 'destination' && selectedDestinations.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text('مقصدهای انتخاب‌شده: ' + selectedDestinations.length.toString(),
              style: const TextStyle(color: Colors.white70, fontSize: 11)),
            Wrap(
              spacing: 5, runSpacing: 5,
              children: selectedDestinations.asMap().entries.map((entry) => Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(color: const Color(0xFF00BAA9).withOpacity(0.18),
                  borderRadius: BorderRadius.circular(8)),
                child: Text('مقصد انتخابی ' + (entry.key + 1).toString() + ': ' + entry.value,
                  style: const TextStyle(color: Colors.white, fontSize: 10)),
              )).toList(),
            ),
            const SizedBox(height: 8),
            SizedBox(width: double.infinity,
              child: ElevatedButton(
                onPressed: onContinue,
                style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF00BAA9), foregroundColor: Colors.white),
                child: const Text('پایان انتخاب مقصدها و ادامه'),
              ),
            ),
          ],
        ],
      ),
    );
  }
}"""
if panel_tail_new not in overlay:
    pos = overlay.rfind(panel_tail)
    if pos < 0:
        raise SystemExit("Confirmation panel insertion point missing")
    overlay = overlay[:pos] + panel_tail_new + overlay[pos + len(panel_tail):]

# Pass every route stop to the map and draw a marker for each one.
overlay = replace_once(overlay,
    "  List<List<double>> _routePoints = [];",
    "  List<List<double>> _routePoints = [];\n  List<List<double>> _routeStopPoints = [];",
    "route stop marker state")
overlay = replace_once(overlay,
"""          _routePoints = rawPoints == null
              ? []
              : rawPoints.map((point) => (point as List)
                  .map((value) => (value as num).toDouble()).toList()).toList();""",
"""          _routePoints = rawPoints == null
              ? []
              : rawPoints.map((point) => (point as List)
                  .map((value) => (value as num).toDouble()).toList()).toList();
          final rawStops = data['routeStopPoints'] as List?;
          _routeStopPoints = rawStops == null ? [] : rawStops.map((point) =>
              (point as List).map((value) => (value as num).toDouble()).toList()).toList();""",
"receive route stop markers")
overlay = replace_once(overlay,
    "                routePoints: _routePoints,\n                rank: _rank,",
    "                routePoints: _routePoints,\n                routeStopPoints: _routeStopPoints,\n                rank: _rank,",
    "pass route stop markers")
overlay = replace_once(overlay,
    "  final List<List<double>> routePoints;\n  final TripRank? rank;",
    "  final List<List<double>> routePoints;\n  final List<List<double>> routeStopPoints;\n  final TripRank? rank;",
    "review route stop property")
overlay = replace_once(overlay,
    "    required this.routeMessage, required this.routePoints, required this.rank,",
    "    required this.routeMessage, required this.routePoints,\n    required this.routeStopPoints, required this.rank,",
    "review route stop constructor")
overlay = replace_once(overlay,
    "_OrderMiniMap(routePoints: routePoints, routeStatus: routeStatus)",
    "_OrderMiniMap(routePoints: routePoints, routeStopPoints: routeStopPoints, routeStatus: routeStatus)",
    "pass stops to mini map")
overlay = replace_once(overlay,
    "  final List<List<double>> routePoints;\n  final String? routeStatus;\n  const _OrderMiniMap({required this.routePoints, required this.routeStatus});",
    "  final List<List<double>> routePoints;\n  final List<List<double>> routeStopPoints;\n  final String? routeStatus;\n  const _OrderMiniMap({required this.routePoints, required this.routeStopPoints, required this.routeStatus});",
    "mini map stop input")
overlay = replace_once(overlay,
"""          markers: [
            NeshanMarker(id: 'offer-origin', position: origin),
            NeshanMarker(id: 'offer-destination', position: destination),
          ],""",
"""          markers: (widget.routeStopPoints.isEmpty
              ? [widget.routePoints.first, widget.routePoints.last]
              : widget.routeStopPoints).asMap().entries
              .where((entry) => entry.value.length >= 2)
              .map((entry) => NeshanMarker(
                id: 'offer-stop-' + entry.key.toString(),
                position: LatLng(entry.value[0], entry.value[1]),
                title: entry.key == 0 ? 'مبدأ سفارش' : 'مقصد ' + entry.key.toString(),
                color: entry.key == 0 ? const Color(0xFF00BAA9) : const Color(0xFFFFC107),
              )).toList(),""",
    "draw every stop marker")

overlay_file.write_text(overlay, encoding="utf-8")
print("Applied ordered multi-stop selection, Neshan legs, totals and mini-map markers.")
