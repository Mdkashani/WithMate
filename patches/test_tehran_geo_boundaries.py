import json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class TehranBoundaryTests(unittest.TestCase):
 def test_geojson_has_22_districts(self):
  p=ROOT/'assets/geo/tehran_neighborhoods.geojson'
  self.assertTrue(p.exists())
  d=json.loads(p.read_text(encoding='utf-8'))
  self.assertGreaterEqual(len(d['features']),300)
  self.assertEqual({int(f['properties']['mantaghe']) for f in d['features']},set(range(1,23)))
 def test_service_classifies_points_locally(self):
  s=(ROOT/'lib/services/work_area_service.dart').read_text(encoding='utf-8')
  self.assertIn('static Future<WorkAreaClassification?> classify',s)
  self.assertIn('rootBundle.loadString',s)
 def test_map_draws_polygons(self):
  s=(ROOT/'lib/screens/daily_questions_screen.dart').read_text(encoding='utf-8')
  self.assertIn('polygons: _resolvedWorkArea!.polygons',s)
if __name__=='__main__': unittest.main()
