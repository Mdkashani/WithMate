import sys
import unittest
from pathlib import Path
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
class WorkAreaPolygonIntegrationTests(unittest.TestCase):
    def test_editor_supports_rectangle_and_freehand(self):
        s=(ROOT/'lib/screens/work_area_editor_screen.dart').read_text(encoding='utf-8')
        for x in ['_DrawingMode.rectangle','_DrawingMode.freehand','onLocationChanged:_centerChanged','WorkAreaGeometry.rectangle','WorkAreaGeometry.simplify']: self.assertIn(x,s)
    def test_store_supports_crud_and_daily_selection(self):
        s=(ROOT/'lib/services/work_area_store.dart').read_text(encoding='utf-8')
        for x in ['static Future<void> save(','static Future<void> delete(','static Future<void> selectForToday(','todayWorkAreaId','savedWorkAreasJson']: self.assertIn(x,s)
    def test_daily_question_uses_polygon_selector(self):
        s=(ROOT/'lib/screens/daily_questions_screen.dart').read_text(encoding='utf-8')
        self.assertIn('WorkAreaManagerScreen(selectMode: true)',s)
        self.assertIn('WorkAreaStore.selectForToday(area.id)',s)
        self.assertIn('مستقل از GPS',s)
        self.assertNotIn('پیدا کردن منطقه روی نقشه نشان',s)
    def test_map_renders_saved_polygons(self):
        s=(ROOT/'lib/screens/map_screen.dart').read_text(encoding='utf-8')
        self.assertIn('polygons: WorkAreaStore.all().map',s)
        self.assertIn('WorkAreaStore.todayId',s)
if __name__=='__main__': unittest.main(argv=[sys.argv[0]])
