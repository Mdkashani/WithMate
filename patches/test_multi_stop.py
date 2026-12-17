import unittest
from multi_stop_location_guard import patch_route_center


class MultiStopLocationGuardTests(unittest.TestCase):
    def test_missing_rider_and_manual_location_fails_instead_of_using_tehran(self):
        source = """  final center = rider ?? AppSettingsService.manualCityCoords() ??
      const GeoPoint(35.6892, 51.3890);"""
        result = patch_route_center(source)
        self.assertIn("if (center == null)", result)
        self.assertIn("'routeStatus': 'failed'", result)
        self.assertNotIn("const GeoPoint(35.6892, 51.3890)", result)

    def test_guard_patch_is_idempotent(self):
        source = """  final center = rider ?? AppSettingsService.manualCityCoords() ??
      const GeoPoint(35.6892, 51.3890);"""
        once = patch_route_center(source)
        self.assertEqual(once, patch_route_center(once))


if __name__ == "__main__":
    unittest.main()
