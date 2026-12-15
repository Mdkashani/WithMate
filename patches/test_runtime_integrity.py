import unittest
from withmate_runtime_integrity import patch_onboarding, patch_map_screen, patch_neshan_service, patch_app_strings


class RuntimeIntegrityTests(unittest.TestCase):
    def test_onboarding_verifies_persistence_and_handles_navigation_failure(self):
        source = """class State {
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
        self.assertIn('bool _isFinishing = false;', result)
        self.assertIn('WidgetsBinding.instance.addPostFrameCallback', result)
        self.assertIn('FocusScope.of(context).unfocus()', result)
        self.assertIn('await box.flush();', result)
        self.assertIn("savedProfile?.onboardingCompleted != true", result)
        self.assertIn('catch (error, stackTrace)', result)
        self.assertIn('Navigator.of(context).pushReplacement', result)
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
        self.assertIn('try {', result)
        self.assertNotIn('?? [origin, destination]', result)
        self.assertEqual(result, patch_map_screen(result))

    def test_advanced_lifecycle_map_patch_is_preserved(self):
        source = """  Future<void> _load({bool requestGps = true, bool showFeedback = false, bool showLoading = true}) async {
    final realDest = AppSettingsService.currentTripDestination();
    final destination = realDest == null ? null : LatLng(realDest.latitude, realDest.longitude);
    _controller.updatePolylines(points.isEmpty ? <NeshanPolyline>[] : [route]);
  }
              onPressed: onStart,
  Text(strings.mapRouteUnavailable);"""
        result = patch_map_screen(source)
        self.assertIn('Future<void> _load({bool requestGps = true', result)
        self.assertIn('points.isEmpty ? <NeshanPolyline>[]', result)
        self.assertIn('onPressed: route == null ? null : onStart', result)
        self.assertEqual(result, patch_map_screen(result))

    def test_map_status_messages_are_localized(self):
        source = "  String get kmUnit => _t('کیلومتر', 'km');"
        result = patch_app_strings(source)
        self.assertIn('String get mapRouteUnavailable', result)
        self.assertNotIn('String get routeUnavailable', result)
        self.assertEqual(result, patch_app_strings(result))

    def test_neshan_rejects_invalid_metrics_and_never_fabricates_polyline(self):
        source = """      if (points.isEmpty) {
        points.addAll([
          [originLat, originLng],
          [destLat, destLng],
        ]);
      }

      return NeshanRoute(
        distanceMeters: ((leg['distance'] as Map<String, dynamic>?)?['value'] as num?)?.toDouble() ?? 0,
        durationSeconds: ((leg['duration'] as Map<String, dynamic>?)?['value'] as num?)?.toDouble() ?? 0,
        polylinePoints: points,
      );"""
        result = patch_neshan_service(source)
        self.assertNotIn('points.addAll([', result)
        self.assertIn('distanceMeters <= 0 || durationSeconds <= 0', result)
        self.assertIn('polylinePoints: points', result)
        self.assertEqual(result, patch_neshan_service(result))

