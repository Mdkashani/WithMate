import unittest
from withmate_runtime_integrity import (
    patch_onboarding, patch_map_screen, patch_neshan_service,
    patch_app_strings, patch_main, patch_current_trip_clear,
)


class RuntimeIntegrityTests(unittest.TestCase):
    def test_onboarding_navigation_and_persistence_are_nonblocking(self):
        source = """import 'dashboard_screen.dart';
class State {
  int _currentStep = 0;
  void _goNext() { setState(() => _currentStep++); _pageController.nextPage(duration: const Duration(milliseconds: 300), curve: Curves.easeInOut); }
  void _goBack() { setState(() => _currentStep--); _pageController.previousPage(duration: const Duration(milliseconds: 300), curve: Curves.easeInOut); }
  Future<void> _finishOnboarding() async {
    final profile = UserProfile(name: 'x', onboardingCompleted: true);
    final box = Hive.box<UserProfile>(HiveBoxes.userProfile);
    await box.put('profile', profile);
    if (!mounted) return;
    Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => const DashboardScreen()));
  }
}"""
        result = patch_onboarding(source)
        self.assertIn('WidgetsBinding.instance.addPostFrameCallback', result)
        self.assertIn('FocusScope.of(context).unfocus()', result)
        self.assertIn('await box.flush();', result)
        self.assertIn("savedProfile?.onboardingCompleted != true", result)
        self.assertNotIn('await NotificationService.instance.scheduleDailyMorningAlarm', result)
        self.assertIn('.then<void>', result)
        self.assertIn('Navigator.of(context).pushReplacement', result)
        self.assertIn("import 'daily_questions_screen.dart';", result)
        self.assertIn('const DailyQuestionsScreen()', result)
        self.assertEqual(result, patch_onboarding(result))

    def test_map_does_not_invent_destination_or_straight_line(self):
        source = """  Future<void> _load() async {
  final realDest = AppSettingsService.currentTripDestination();
  final destination = realDest != null ? LatLng(realDest.latitude, realDest.longitude) : LatLng(origin.latitude + 0.01, origin.longitude + 0.02);
  final route = await NeshanService.getRoute(originLat: origin.latitude, originLng: origin.longitude, destLat: destination.latitude, destLng: destination.longitude);
  final points = route?.polylinePoints.map((p) => LatLng(p[0], p[1])).toList() ?? [origin, destination];
}"""
        result = patch_map_screen(source)
        self.assertNotIn('origin.latitude + 0.01', result)
        self.assertIn('final destination = realDest == null', result)
        self.assertIn('if (route != null && route.polylinePoints.isNotEmpty)', result)
        self.assertNotIn('?? [origin, destination]', result)
        self.assertEqual(result, patch_map_screen(result))

    def test_advanced_lifecycle_map_patch_is_preserved(self):
        source = """  Future<void> _load({bool requestGps = true, bool showFeedback = false, bool showLoading = true}) async {
    final realDest = AppSettingsService.currentTripDestination();
    final destination = realDest == null ? null : LatLng(realDest.latitude, realDest.longitude);
    _controller.updatePolylines(points.isEmpty ? <NeshanPolyline>[] : [route]);
  }
              onPressed: onStart,"""
        result = patch_map_screen(source)
        self.assertIn('Future<void> _load({bool requestGps = true', result)
        self.assertIn('points.isEmpty ? <NeshanPolyline>[]', result)
        self.assertIn('onPressed: route == null ? null : onStart', result)
        self.assertEqual(result, patch_map_screen(result))

    def test_previous_destination_is_cleared_before_new_offer(self):
        settings = "  static GeoPoint? currentTripDestination() { return null; }"
        result = patch_current_trip_clear(settings)
        self.assertIn('clearCurrentTripDestination()', result)
        self.assertIn("_box.delete('currentTripDestLat')", result)
        main = """  TripSessionService.instance.beginDirectOffer(
    originText: origin,
    fareText: fare,
  );
  final center = rider ?? AppSettingsService.manualCityCoords() ??
      const GeoPoint(35.6892, 51.3890);"""
        patched = patch_main(main)
        self.assertIn('await AppSettingsService.clearCurrentTripDestination()', patched)
        self.assertIn('if (center == null)', patched)
        self.assertNotIn('35.6892', patched)
        self.assertEqual(patched, patch_main(patched))

    def test_map_status_messages_are_localized(self):
        source = "  String get kmUnit => _t('کیلومتر', 'km');"
        result = patch_app_strings(source)
        self.assertIn('String get mapRouteUnavailable', result)
        self.assertEqual(result, patch_app_strings(result))

    def test_neshan_parser_supports_motorcycle_and_official_polyline_shapes(self):
        source = """String type = 'car';
      // NOTE: field names below follow the typical Google-Directions-style
      final routes = data['routes'] as List?;
      if (routes == null || routes.isEmpty) return null;
      final route = routes[0] as Map<String, dynamic>;
      final legs = route['legs'] as List?;
      if (legs == null || legs.isEmpty) return null;
      final leg = legs[0] as Map<String, dynamic>;
      final points = <List<double>>[];
      final steps = leg['steps'] as List?;
      if (steps != null) {
        for (final step in steps) {
          final loc = (step as Map<String, dynamic>)['startLocation'] as Map<String, dynamic>?;
          if (loc != null) {
            points.add([(loc['latitude'] as num).toDouble(), (loc['longitude'] as num).toDouble()]);
          }
        }
      }
      final distanceMeters = ((leg['distance'] as Map<String, dynamic>?)?['value'] as num?)?.toDouble() ?? 0;
      final durationSeconds = ((leg['duration'] as Map<String, dynamic>?)?['value'] as num?)?.toDouble() ?? 0;
      return NeshanRoute(
        distanceMeters: distanceMeters,
        durationSeconds: durationSeconds,
        polylinePoints: points,
      );
    } catch (_) {
      return null;
    }
  }

  /// Text search for places (Neshan v3 Search API)
"""
        result = patch_neshan_service(source)
        self.assertIn("String type = 'motorcycle'", result)
        self.assertIn("route['overviewPolyline']", result)
        self.assertIn("leg['directionSteps']", result)
        self.assertIn('decodePolyline(overviewEncoded)', result)
        self.assertIn('static List<List<double>> decodePolyline(String encoded)', result)
        self.assertIn('distanceMeters <= 0 || durationSeconds <= 0', result)
        self.assertNotIn('points.addAll([', result)
        self.assertEqual(result, patch_neshan_service(result))


if __name__ == '__main__':
    unittest.main()
