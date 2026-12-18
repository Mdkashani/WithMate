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

map='lib/screens/map_screen.dart'
replace_once(map,"import '../services/app_settings_service.dart';",
"import '../services/app_settings_service.dart';\nimport '../services/work_area_store.dart';\nimport 'work_area_editor_screen.dart';",'map imports')
replace_once(map,"      appBar: AppBar(title: Text(strings.smartMap)),",
"      appBar: AppBar(title: Text(strings.smartMap), actions: [IconButton(\n        tooltip: 'مدیریت محدوده‌های کاری', icon: const Icon(Icons.layers_outlined),\n        onPressed: () async { await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const WorkAreaManagerScreen())); if (mounted) setState(() {}); },\n      )]),",'map manager entry point')
replace_once(map,"          mapKey: _mapKey, controller: _controller,\n",
"            controller: _controller,\n            polygons: WorkAreaStore.all().map((area) => NeshanPolygon(\n              id: area.id,\n              coordinates: area.points.map((point) => LatLng(point.latitude, point.longitude)).toList(),\n              fillColor: area.id == WorkAreaStore.todayId ? AppColors.primaryTeal : AppColors.accentOrange,\n              fillOpacity: area.id == WorkAreaStore.todayId ? 0.24 : 0.10,\n              strokeColor: area.id == WorkAreaStore.todayId ? AppColors.primaryTeal : AppColors.accentOrange,\n              strokeWidth: area.id == WorkAreaStore.todayId ? 3 : 2,\n            )).toList(),\n            config: NeshanMapConfig(",'map polygon overlays')
print('Integrated polygon selector and map overlays.')
