from pathlib import Path
import sys
root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

def edit(path, old, new, label):
    f = root / path
    s = f.read_text(encoding="utf-8")
    if new in s:
        print("Already applied:", label)
        return
    if old not in s:
        raise SystemExit("Patch anchor not found: " + label + " (" + path + ")")
    f.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("Patched:", label)

# Parse only explicit route labels and unambiguous list separators.
parser = r"""class TripStopParser {
  static List<String> parse(String? raw) {
    if (raw == null || raw.trim().isEmpty) return const [];
    final normalized = raw
        .replaceAll(RegExp(r'مسیر\\s*[0-9۰-۹٠-٩]+\\s*[:：،-]?'), '\\n')
        .replaceAll('؛', '\\n')
        .replaceAll(';', '\\n')
        .replaceAll('→', '\\n')
        .replaceAll('\\r', '\\n');
    final seen = <String>{};
    final result = <String>[];
    for (final part in normalized.split('\\n')) {
      final value = part.trim().replaceAll(RegExp(r'^[،,:：\\-\\s]+|[،,:：\\-\\s]+$'), '');
      if (value.isEmpty) continue;
      if (seen.add(value)) result.add(value);
    }
    return result;
  }
}
"""
parser = parser.replace(chr(92) * 2, chr(92))
service = root / "lib/services/trip_stop_parser.dart"
service.parent.mkdir(parents=True, exist_ok=True)
if not service.exists():
    service.write_text("import 'package:flutter/foundation.dart';" + chr(10) * 2 + parser, encoding="utf-8")
elif "class TripStopParser" not in service.read_text(encoding="utf-8"):
    raise SystemExit("Unexpected trip_stop_parser.dart")
test = """import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/trip_stop_parser.dart';
void main() {
  group('TripStopParser', () {
    test('parses labelled Persian stops in order', () {
      expect(TripStopParser.parse('مسیر ۱: آزادی\\\\nمسیر ۲: ونک'), ['آزادی', 'ونک']);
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
test = test.replace(chr(92) * 2, chr(92))
test_file = root / "test/trip_stop_parser_test.dart"
test_file.parent.mkdir(parents=True, exist_ok=True)
test_file.write_text(test, encoding="utf-8")

main_file = root / "lib/main.dart"
main = main_file.read_text(encoding="utf-8")
if "services/trip_stop_parser.dart" not in main:
    anchor = "import 'services/trip_session_service.dart';"
    if anchor not in main: raise SystemExit("TripSessionService import anchor missing")
    main = main.replace(anchor, anchor + chr(10) + "import 'services/trip_stop_parser.dart';", 1)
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

start = main.find("Future<void> _processOffer({")
end = main.find("Future<Map<String, dynamic>> _resolveRoute(", start)
if start < 0 or end < 0: raise SystemExit("Offer pipeline anchors missing")
process = r"""Future<void> _processOffer({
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

  // Update the bubble before any network request.
  await FlutterOverlayWindow.shareData({
    'type': 'tripFields', 'origin': origin, 'destination': label,
    'destinations': stops, 'fare': fare, 'routeStatus': 'calculating',
    'routeMessage': 'در حال بررسی مقصدها و محاسبه مسیر...',
  });

  Map<String, dynamic> routeInfo;
  try {
    routeInfo = await _resolveRoute(origin, stops).timeout(const Duration(seconds: 30));
  } catch (error, stackTrace) {
    debugPrint('WithMate route timeout/error: $error');
    debugPrintStack(stackTrace: stackTrace);
    routeInfo = {'routeStatus': 'failed', 'routeMessage': 'دریافت مسیر کامل نشد؛ اتصال و سرویس نشان را بررسی کنید.'};
  }
  if (generation != _offerGeneration) return;
  await FlutterOverlayWindow.shareData({
    'type': 'tripFields', 'origin': origin, 'destination': label,
    'destinations': stops, 'fare': fare, ...routeInfo,
  });
  if (routeInfo['routeStatus'] != 'ready') return;
  final goal = TripSessionService.instance.hourlyGoalProvider();
  if (goal <= 0 || !goal.isFinite) {
    await FlutterOverlayWindow.shareData({
      'type': 'tripFields', 'origin': origin, 'destination': label,
      'destinations': stops, 'fare': fare, ...routeInfo,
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
  await TripSessionService.instance.rankDirectOffer(
    originText: origin, destinationText: label, fareText: fare,
    pickupMinutes: pickupMinutes, pickupDistanceKm: pickupKm,
    deliveryMinutes: deliveryMinutes, deliveryDistanceKm: deliveryKm,
  );
}

/// Resolve each stop in the given order and request every real Neshan leg.
/// No stop is silently dropped and no straight-line fallback is generated.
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
    final stops = <GeoPoint>[];
    final stopDetails = <Map<String, dynamic>>[];
    for (var i = 0; i < searches.length; i++) {
      if (searches[i].isEmpty) {
        return {'routeStatus': 'failed', 'routeMessage': 'مقصد ' + (i + 1).toString() + ' در نشان پیدا نشد.'};
      }
      final loc = searches[i].first['location'] as Map<String, dynamic>?;
      if (loc == null || loc['x'] is! num || loc['y'] is! num) {
        return {'routeStatus': 'failed', 'routeMessage': 'مختصات مقصد ' + (i + 1).toString() + ' معتبر نیست.'};
      }
      final point = GeoPoint((loc['y'] as num).toDouble(), (loc['x'] as num).toDouble());
      stops.add(point);
      stopDetails.add({'name': destinationTexts[i], 'lat': point.latitude, 'lng': point.longitude});
    }

    final pickupFuture = rider == null ? Future<NeshanRoute?>.value(null) :
      NeshanService.getRoute(originLat: rider.latitude, originLng: rider.longitude,
        destLat: originPoint.latitude, destLng: originPoint.longitude)
        .timeout(const Duration(seconds: 10));
    final legs = <NeshanRoute>[];
    var from = originPoint;
    for (var i = 0; i < stops.length; i++) {
      final to = stops[i];
      final leg = await NeshanService.getRoute(originLat: from.latitude, originLng: from.longitude,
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
      destinationText: destinationTexts.last, lat: last.latitude, lng: last.longitude);
    return {
      'routeStatus': pickupMinutes != null && pickupKm != null ? 'ready' : 'partial',
      'routeMessage': 'مسیر ' + stops.length.toString() + ' مقصد به ترتیب محاسبه شد.',
      'pickupEtaMinutes': pickupMinutes, 'pickupDistanceKm': pickupKm,
      'deliveryEtaMinutes': seconds / 60, 'deliveryDistanceKm': meters / 1000,
      'etaMinutes': pickupMinutes == null ? null : pickupMinutes + seconds / 60,
      'distanceKm': pickupKm == null ? null : pickupKm + meters / 1000,
      'routePoints': points,
      'routeStopPoints': <List<double>>[
        [originPoint.latitude, originPoint.longitude],
        ...stops.map((p) => [p.latitude, p.longitude]),
      ],
      'destinationStops': stopDetails,
      'destinationLat': last.latitude, 'destinationLng': last.longitude,
    };
  } catch (error, stackTrace) {
    debugPrint('WithMate multi-stop routing failed: $error');
    debugPrintStack(stackTrace: stackTrace);
    return {'routeStatus': 'failed', 'routeMessage': 'خطا در سرویس نشان؛ تحلیل مسیر کامل نشد.'};
  }
}
"""
main = main.substring(0, start) + process + main.substring(end);
main_file.write_text(main, encoding="utf-8");

const overlayFile = root / "lib/overlay/profitability_overlay.dart";
let o = overlayFile.read_text(encoding="utf-8");
function rep(oldText, newText, label) {
  if (o.includes(newText)) return;
  if (!o.includes(oldText)) throw new Error("Overlay anchor missing: " + label);
  o = o.replace(oldText, newText);
}
rep("  final Map<String, String> _selectedOfferFields = {};",
    "  final Map<String, String> _selectedOfferFields = {};\n  final List<String> _selectedDestinations = [];", "selected stop state");
rep("          _selectedOfferFields.clear();",
    "          _selectedOfferFields.clear();\n          _selectedDestinations.clear();", "reset selected stops");
rep("                onTap: _confirmTap,\n              )",
    "                onTap: _confirmTap,\n                selectedDestinations: _selectedDestinations,\n                onContinue: _continueDestinationSelection,\n              )", "confirmation panel callbacks");

const oldConfirm = r"""  Future<void> _confirmTap(ExtractedTextBlock block, Size screenSize) async {
    final xRatio = (block.left + block.right) / 2 / screenSize.width;
    final yRatio = (block.top + block.bottom) / 2 / screenSize.height;

    await _templateLearning.confirmField(
      appPackage: _confirmPackage!,
      fieldType: _confirmField,
      xRatio: xRatio,
      yRatio: yRatio,
    );

    // Relay to the background isolate (see the matching overlayListener in
    // backgroundServiceMain(), main.dart) so its own, separate
    // Box<TripFieldTemplate> handle gets this write too, instead of
    // depending on whether Hive makes one isolate's write visible through
    // another isolate's already-open handle on the same box file.
    FlutterOverlayWindow.shareData({
      'type': 'templateFieldConfirmed',
      'package': _confirmPackage,
      'fieldType': _confirmField,
      'xRatio': xRatio,
      'yRatio': yRatio,
    });

    if (_confirmField == 'origin') {
      setState(() => _confirmField = 'destination');
    } else if (_confirmField == 'destination') {
      setState(() => _confirmField = 'fare');
    } else {
      // All 3 fields confirmed for this offer - back to the normal chip.
      setState(() {
        _confirmPackage = null;
        _confirmBlocks = null;
      });
    }
  }""";
const newConfirm = r"""  Future<void> _confirmTap(ExtractedTextBlock block, Size screenSize) async {
    final value = block.text.trim();
    if (value.isEmpty) return;
    final xRatio = (block.left + block.right) / 2 / screenSize.width;
    final yRatio = (block.top + block.bottom) / 2 / screenSize.height;
    final firstDestination = _confirmField != 'destination' || _selectedDestinations.isEmpty;
    if (firstDestination) {
      await _templateLearning.confirmField(
        appPackage: _confirmPackage!, fieldType: _confirmField,
        xRatio: xRatio, yRatio: yRatio,
      );
      FlutterOverlayWindow.shareData({
        'type': 'templateFieldConfirmed', 'package': _confirmPackage,
        'fieldType': _confirmField, 'xRatio': xRatio, 'yRatio': yRatio,
      });
    }
    if (_confirmField == 'origin') {
      _selectedOfferFields['origin'] = value;
      setState(() => _confirmField = 'destination');
    } else if (_confirmField == 'destination') {
      setState(() {
        if (!_selectedDestinations.contains(value)) _selectedDestinations.add(value);
      });
    } else {
      _selectedOfferFields['fare'] = value;
      final stops = List<String>.from(_selectedDestinations);
      FlutterOverlayWindow.shareData({
        'type': 'confirmedOffer', 'package': _confirmPackage,
        'origin': _selectedOfferFields['origin'],
        'destination': stops.join(' ← '),
        'destinations': stops,
        'fare': _selectedOfferFields['fare'],
      });
      setState(() {
        _destination = stops.join(' ← ');
        _fare = _parseNumber(_selectedOfferFields['fare']);
        _etaMinutes = null; _distanceKm = null; _rank = null;
        _confirmPackage = null; _confirmBlocks = null;
      });
    }
  }

  void _continueDestinationSelection() {
    if (_selectedDestinations.isEmpty) return;
    setState(() {
      _selectedOfferFields['destination'] = _selectedDestinations.join(' ← ');
      _confirmField = 'fare';
    });
  }""";
rep(oldConfirm, newConfirm, "multi-select confirmation logic");

rep(
"""  final Future<void> Function(ExtractedTextBlock block, Size screenSize) onTap;

  const _ConfirmationPanel({required this.blocks, required this.activeField, required this.onTap});""",
"""  final Future<void> Function(ExtractedTextBlock block, Size screenSize) onTap;
  final List<String> selectedDestinations;
  final VoidCallback onContinue;

  const _ConfirmationPanel({
    required this.blocks, required this.activeField, required this.onTap,
    required this.selectedDestinations, required this.onContinue,
  });""", "confirmation panel properties");

const panelTail = r"""          ),
        ],
      ),
    );
  }
}""";
const panelTailNew = r"""          ),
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
                child: Text('مسیر ' + (entry.key + 1).toString() + ': ' + entry.value,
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
}""";
if (!o.includes(panelTailNew)) {
  const pos = o.lastIndexOf(panelTail);
  if (pos < 0) throw new Error("Confirmation panel insertion point missing");
  o = o.substring(0, pos) + panelTailNew + o.substring(pos + panelTail.length);
}

// Route map shows every stop, not only the first and last.
rep("  List<List<double>> _routePoints = [];",
    "  List<List<double>> _routePoints = [];\n  List<List<double>> _routeStopPoints = [];", "route stop marker state");
rep(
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
              (point as List).map((value) => (value as num).toDouble()).toList()).toList();""", "receive route stop markers");
rep("                routePoints: _routePoints,\n                rank: _rank,",
    "                routePoints: _routePoints,\n                routeStopPoints: _routeStopPoints,\n                rank: _rank,", "pass route stop markers");
rep("  final List<List<double>> routePoints;\n  final TripRank? rank;",
    "  final List<List<double>> routePoints;\n  final List<List<double>> routeStopPoints;\n  final TripRank? rank;", "review route stop property");
rep("    required this.routeMessage, required this.routePoints, required this.rank,",
    "    required this.routeMessage, required this.routePoints,\n    required this.routeStopPoints, required this.rank,", "review route stop constructor");
rep("_OrderMiniMap(routePoints: routePoints, routeStatus: routeStatus)",
    "_OrderMiniMap(routePoints: routePoints, routeStopPoints: routeStopPoints, routeStatus: routeStatus)", "pass stops to mini map");
rep(
"  final List<List<double>> routePoints;\n  final String? routeStatus;\n  const _OrderMiniMap({required this.routePoints, required this.routeStatus});",
"  final List<List<double>> routePoints;\n  final List<List<double>> routeStopPoints;\n  final String? routeStatus;\n  const _OrderMiniMap({required this.routePoints, required this.routeStopPoints, required this.routeStatus});",
"mini map stop input");
rep(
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
              )).toList(),""", "draw every stop marker");
overlayFile.write_text(o, encoding="utf-8");
print("Applied multi-stop selection, ordered routing, totals and mini-map markers.");
