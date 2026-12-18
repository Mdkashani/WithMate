"""Integrate editable user-drawn polygons after the legacy daily-area patch."""
from pathlib import Path
import sys
root=Path(sys.argv[1])

def replace_once(path,old,new,label):
    p=root/path
    s=p.read_text(encoding='utf-8')
    if new in s:return
    if old not in s:raise SystemExit('Work-area patch anchor missing: '+label+' ('+path+')')
    p.write_text(s.replace(old,new,1),encoding='utf-8')

daily='lib/screens/daily_questions_screen.dart'
replace_once(daily,"import 'dashboard_screen.dart';",
"import 'dashboard_screen.dart';\nimport 'work_area_editor_screen.dart';\nimport '../models/work_area.dart';\nimport '../services/work_area_store.dart';",'daily imports')

old=r'''            _Question(
              number: 5,
              text: strings.areaToday,
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                TextField(
                  controller: _areaController,
                  style: TextStyle(color: onSurface),
                  decoration: _decoration(context, strings.areaHint),
                  onChanged: (_) => setState(() { _resolvedWorkArea = null; _workAreaError = null; }),
                ),
                const SizedBox(height: AppSpacing.sm),
                SizedBox(width: double.infinity, child: OutlinedButton.icon(
                  onPressed: _resolvingWorkArea || _areaController.text.trim().isEmpty ? null : _resolveWorkArea,
                  icon: _resolvingWorkArea
                      ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.map_outlined),
                  label: Text(_resolvingWorkArea ? 'در حال پیدا کردن منطقه...' : 'پیدا کردن منطقه روی نقشه نشان'),
                )),
                if (_workAreaError != null) Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(_workAreaError!, style: const TextStyle(color: AppColors.errorRed, fontSize: 12)),
                ),
                if (_resolvedWorkArea != null) ...[
                  const SizedBox(height: AppSpacing.sm),
                  Container(
                    height: 190,
                    clipBehavior: Clip.antiAlias,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(AppRadius.lg),
                      border: Border.all(color: AppColors.primaryTeal.withOpacity(0.55)),
                    ),
                    child: Stack(children: [
                      NeshanMap(
                        mapKey: _mapKey,
                        controller: _workAreaMapController,
                        config: NeshanMapConfig(
                          initialCenter: LatLng(_resolvedWorkArea!.latitude, _resolvedWorkArea!.longitude),
                          initialZoom: 14,
                        ),
                      ),
                      const IgnorePointer(child: Center(
                        child: Icon(Icons.location_on, color: AppColors.errorRed, size: 38),
                      )),
                      Positioned(left: 8, right: 8, bottom: 8, child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                        decoration: BoxDecoration(color: AppColors.darkNavy.withOpacity(0.88), borderRadius: BorderRadius.circular(8)),
                        child: Text('محدوده انتخابی: ' + _areaController.text.trim(),
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w600)),
                      )),
                    ]),
                  ),
                  const SizedBox(height: 4),
                  Text('نقشه روی مختصات منطقه کاری تنظیم شد؛ موقعیت GPS تو مستقل باقی می‌ماند.',
                    style: TextStyle(color: onSurface.withOpacity(0.62), fontSize: 11)),
                ],
              ]),
            ),'''
new=r'''            _Question(
              number: 5,
              text: strings.areaToday,
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                SizedBox(width: double.infinity, child: OutlinedButton.icon(
                  onPressed: () async {
                    final area = await Navigator.of(context).push<WorkArea>(
                      MaterialPageRoute(builder: (_) => const WorkAreaManagerScreen(selectMode: true)),
                    );
                    if (area == null || !mounted) return;
                    await WorkAreaStore.selectForToday(area.id);
                    final center = area.center;
                    setState(() {
                      _areaController.text = area.name;
                      _resolvedWorkArea = WorkAreaSelection(name: area.name, latitude: center.latitude, longitude: center.longitude);
                      _workAreaError = null;
                    });
                  },
                  icon: const Icon(Icons.draw_outlined),
                  label: Text(_areaController.text.trim().isEmpty
                    ? 'انتخاب یا ترسیم محدوده کاری'
                    : 'محدوده امروز: ' + _areaController.text.trim()),
                )),
                if (_areaController.text.trim().isNotEmpty) ...[
                  const SizedBox(height: AppSpacing.sm),
                  Text('محدوده انتخاب‌شده مستقل از GPS و مستقل از اپ سفارش‌گیری ذخیره می‌شود.',
                    style: TextStyle(color: onSurface.withOpacity(0.62), fontSize: 11)),
                ],
              ]),
            ),'''
old = old.replace("Text('محدوده انتخابی: ' + _areaController.text.trim(),", "Text('محدوده انتخابی: " + chr(36) + "{_areaController.text.trim()}',")
replace_once(daily,old,new,'daily polygon selector')

map_path='lib/screens/map_screen.dart'
map_file=root/map_path
map_source=map_file.read_text(encoding='utf-8')
if "import 'work_area_editor_screen.dart';" not in map_source:
    anchor="import '../services/app_settings_service.dart';"
    if anchor not in map_source: raise SystemExit('Work-area patch anchor missing: map settings import')
    map_source=map_source.replace(anchor,anchor+"\nimport '../services/work_area_store.dart';\nimport 'work_area_editor_screen.dart';",1)
elif "import '../services/work_area_store.dart';" not in map_source:
    anchor="import '../services/app_settings_service.dart';"
    map_source=map_source.replace(anchor,anchor+"\nimport '../services/work_area_store.dart';",1)

if "WorkAreaManagerScreen()" not in map_source:
    old_appbar="appBar: AppBar(title: Text(strings.smartMap)),"
    new_appbar="""appBar: AppBar(title: Text(strings.smartMap), actions: [IconButton(
        tooltip: 'مدیریت محدوده‌های کاری', icon: const Icon(Icons.layers_outlined),
        onPressed: () async { await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const WorkAreaManagerScreen())); if (mounted) setState(() {}); },
      )]),"""
    if old_appbar in map_source:
        map_source=map_source.replace(old_appbar,new_appbar,1)
    else:
        raise SystemExit('Work-area patch anchor missing: map app bar')

if "polygons: WorkAreaStore.all().map" not in map_source:
    widget=map_source.find('NeshanMap(')
    key_line=map_source.find('mapKey:',widget)
    if widget<0 or key_line<0: raise SystemExit('Work-area patch anchor missing: Neshan map widget')
    line_end=map_source.find('\n',key_line)
    if line_end<0: raise SystemExit('Work-area patch anchor missing: Neshan map key line')
    polygons="""            polygons: WorkAreaStore.all().map((area) => NeshanPolygon(
              id: area.id,
              coordinates: area.points.map((point) => LatLng(point.latitude, point.longitude)).toList(),
              fillColor: area.id == WorkAreaStore.todayId ? AppColors.primaryTeal : AppColors.accentOrange,
              fillOpacity: area.id == WorkAreaStore.todayId ? 0.24 : 0.10,
              strokeColor: area.id == WorkAreaStore.todayId ? AppColors.primaryTeal : AppColors.accentOrange,
              strokeWidth: area.id == WorkAreaStore.todayId ? 3 : 2,
            )).toList(),
"""
    map_source=map_source[:line_end+1]+polygons+map_source[line_end+1:]
map_file.write_text(map_source,encoding='utf-8')
print('Integrated polygon selector, management entry point and map overlays.')
