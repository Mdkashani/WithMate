import 'dart:convert';
import 'package:hive/hive.dart';
import '../models/work_area.dart';
import '../utils/constants.dart';

class WorkAreaStore {
  static const _areasKey = 'savedWorkAreasJson';
  static Box get _box => Hive.box(HiveBoxes.appSettings);
  static List<WorkArea> all() {
    final raw = _box.get(_areasKey);
    if (raw is! String || raw.isEmpty) return const [];
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) return const [];
      return decoded.whereType<Map>().map((item) {
        try { return WorkArea.fromJson(Map<String,dynamic>.from(item)); } catch (_) { return null; }
      }).whereType<WorkArea>().toList(growable:false);
    } catch (_) { return const []; }
  }
  static Future<void> save(WorkArea area) async {
    if (area.name.trim().isEmpty) throw ArgumentError('نام محدوده الزامی است.');
    if (!WorkAreaGeometry.isValid(area.points)) throw ArgumentError('محدوده باید حداقل سه نقطه معتبر داشته باشد.');
    final areas = all().where((item) => item.id != area.id).toList();
    areas.add(WorkArea(id: area.id, name: area.name.trim(), points: List.unmodifiable(area.points), createdAt: area.createdAt, source: 'user_drawn'));
    await _box.put(_areasKey, jsonEncode(areas.map((item) => item.toJson()).toList()));
  }
  static Future<void> delete(String id) async {
    final areas = all().where((item) => item.id != id).toList();
    await _box.put(_areasKey, jsonEncode(areas.map((item) => item.toJson()).toList()));
    if (_box.get('todayWorkAreaId') == id) await clearToday();
  }
  static WorkArea? byId(String id) {
    for (final area in all()) { if (area.id == id) return area; }
    return null;
  }
  static String? get todayId => _box.get('todayWorkAreaDate') == _todayKey() ? _box.get('todayWorkAreaId') as String? : null;
  static WorkArea? get todayArea { final id = todayId; return id == null ? null : byId(id); }
  static Future<void> selectForToday(String id) async {
    final area = byId(id);
    if (area == null) throw StateError('محدوده انتخاب‌شده دیگر وجود ندارد.');
    final center = area.center;
    await _box.put('todayWorkAreaDate', _todayKey());
    await _box.put('todayWorkAreaId', area.id);
    await _box.put('todayWorkAreaName', area.name);
    await _box.put('todayWorkAreaLat', center.latitude);
    await _box.put('todayWorkAreaLng', center.longitude);
  }
  static Future<void> clearToday() async {
    for (final key in ['todayWorkAreaId','todayWorkAreaDate','todayWorkAreaName','todayWorkAreaLat','todayWorkAreaLng']) {
      await _box.delete(key);
    }
  }
  static String _todayKey() {
    final now = DateTime.now();
    return now.year.toString() + '-' + now.month.toString().padLeft(2,'0') + '-' + now.day.toString().padLeft(2,'0');
  }
}
