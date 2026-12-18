import sys
import unittest
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')

class DailyWorkAreaRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = (ROOT / 'lib/services/app_settings_service.dart').read_text(encoding='utf-8')
        cls.daily = (ROOT / 'lib/screens/daily_questions_screen.dart').read_text(encoding='utf-8')
        cls.map_screen = (ROOT / 'lib/screens/map_screen.dart').read_text(encoding='utf-8')
        resolver_path = ROOT / 'lib/services/work_area_service.dart'
        cls.resolver = resolver_path.read_text(encoding='utf-8') if resolver_path.exists() else ''

    def test_selected_work_area_coordinates_are_saved_separately_and_day_scoped(self):
        self.assertIn("'todayWorkAreaLat'", self.settings)
        self.assertIn("'todayWorkAreaLng'", self.settings)
        self.assertIn("'todayWorkAreaDate'", self.settings)
        self.assertIn('static GeoPoint? todayWorkAreaCoords()', self.settings)
        self.assertIn("_box.get('todayWorkAreaDate') != _todayKey()", self.settings)
        self.assertIn("_box.delete('currentTripDestLat')", self.settings)
        self.assertIn('AppSettingsService.clearCurrentTripRoute()', self.daily)
        self.assertIn("'lastLat'", self.settings)

    def test_morning_area_question_geocodes_and_previews_the_selected_area(self):
        self.assertIn('WorkAreaService.resolve(', self.daily)
        self.assertIn('AppSettingsService.setTodayWorkArea(', self.daily)
        self.assertIn('NeshanMap(', self.daily)
        self.assertIn('_resolvedWorkArea!.districtNumber != null ? 11 : 14', self.daily)
        self.assertIn('_resolvedWorkArea != null', self.daily)

    def test_resolver_uses_local_tehran_polygons_not_geocoding(self):
        self.assertIn("rootBundle.loadString", self.resolver)
        self.assertIn("static Future<WorkAreaClassification?> classify", self.resolver)
        self.assertIn("_inside(", self.resolver)
        self.assertNotIn("NeshanService.search(", self.resolver)

    def test_full_map_focuses_selected_work_area_when_no_order_is_active(self):
        self.assertIn('AppSettingsService.todayWorkAreaCoords()', self.map_screen)
        self.assertIn('final hasActiveRoute = stops.isNotEmpty', self.map_screen)
        self.assertIn('final workAreaFocus = !hasActiveRoute && workArea != null', self.map_screen)
        self.assertIn(': (workArea ?? (gps != null ? GeoPoint(gps.latitude, gps.longitude) : manual))', self.map_screen)
        self.assertIn('_showingWorkArea ? \'منطقه کاری امروز\' : \'مبدأ سفارش\'', self.map_screen)

    def test_no_fake_offset_destination_is_generated(self):
        self.assertNotIn('origin.latitude + 0.01', self.map_screen)
        self.assertNotIn('origin.longitude + 0.02', self.map_screen)

if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]])
