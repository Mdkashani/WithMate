import json
import sys
import unittest
from pathlib import Path
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
class TehranBoundaryTests(unittest.TestCase):
    def test_geojson_has_all_22_districts(self):
        path = ROOT / "assets/geo/tehran_neighborhoods.geojson"
        self.assertTrue(path.exists())
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(data["features"]), 300)
        self.assertEqual({int(f["properties"]["mantaghe"]) for f in data["features"]}, set(range(1,23)))
    def test_service_has_local_point_in_polygon(self):
        source = (ROOT / "lib/services/work_area_service.dart").read_text(encoding="utf-8")
        self.assertIn("rootBundle.loadString", source)
        self.assertIn("static Future<WorkAreaClassification?> classify", source)
        self.assertIn("_inside(", source)
        map_source = (ROOT / "lib/screens/map_screen.dart").read_text(encoding="utf-8")
        self.assertIn("polygons: _showingWorkArea ? _workAreaPolygons : const []", map_source)
    def test_daily_map_draws_boundaries(self):
        source = (ROOT / "lib/screens/daily_questions_screen.dart").read_text(encoding="utf-8")
        self.assertIn("polygons: _resolvedWorkArea!.polygons", source)
if __name__ == "__main__":
    unittest.main()
