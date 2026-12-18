from pathlib import Path
import json
import shutil
import sys
import urllib.request

root = Path(sys.argv[1])
url = "https://raw.githubusercontent.com/mjalalimanesh/tehran-districts-neighborhoods-map-geojson/dc8fa519061f108fd63fba79f8bd73a2bf9fa69e/tehran_neighborhoods_376.geojson"
asset = root / "assets/geo/tehran_neighborhoods.geojson"
asset.parent.mkdir(parents=True, exist_ok=True)
request = urllib.request.Request(url, headers={"User-Agent": "WithMate/1.0"})
with urllib.request.urlopen(request, timeout=45) as response:
    data = json.loads(response.read().decode("utf-8-sig"))
features, districts = [], set()
for feature in data.get("features", []):
    props, geometry = feature.get("properties") or {}, feature.get("geometry") or {}
    name, district = str(props.get("name") or "").strip(), str(props.get("district") or props.get("mantaghe") or "").strip()
    if name and district.isdigit() and 1 <= int(district) <= 22 and geometry.get("type") in ("Polygon", "MultiPolygon") and geometry.get("coordinates"):
        props["mantaghe"] = int(district)
        features.append(feature)
        districts.add(int(district))
if len(features) < 300 or districts != set(range(1, 23)):
    raise SystemExit("Tehran GeoJSON validation failed: %d features, districts=%s" % (len(features), sorted(districts)))
data["features"] = features
asset.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

source_note = asset.parent / "SOURCE.md"
source_note.write_text("""# Tehran neighborhood boundaries

Source: https://github.com/mjalalimanesh/tehran-districts-neighborhoods-map-geojson
File: tehran_neighborhoods_376.geojson
Pinned source commit: dc8fa519061f108fd63fba79f8bd73a2bf9fa69e

The source includes neighborhood polygons and a municipal district number for each feature.
The source README warns that some neighborhood boundaries may differ from the latest map.tehran.ir.
The source data history is from 2020; treat boundary-edge classifications as provisional until
compared with the current Tehran Municipality GIS layers.
""", encoding="utf-8")

pubspec = root / "pubspec.yaml"
lines = pubspec.read_text(encoding="utf-8").splitlines()
asset_line = "    - assets/geo/tehran_neighborhoods.geojson"
if asset_line not in lines:
    flutter_index = next((i for i, line in enumerate(lines) if line.strip() == "flutter:"), None)
    if flutter_index is None:
        raise SystemExit("pubspec.yaml flutter section missing")
    assets_index = next((i for i in range(flutter_index + 1, len(lines)) if lines[i].strip() == "assets:"), None)
    if assets_index is not None:
        lines.insert(assets_index + 1, asset_line)
    else:
        lines[flutter_index + 1:flutter_index + 1] = ["  assets:", asset_line]
    pubspec.write_text("\n".join(lines) + "\n", encoding="utf-8")

template = Path(__file__).resolve().parents[1] / "lib/services/work_area_service.dart"
if not template.is_file():
    raise SystemExit("Work-area service template missing")
target = root / "lib/services/work_area_service.dart"
target.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(template, target)

daily = root / "lib/screens/daily_questions_screen.dart"
source = daily.read_text(encoding="utf-8")
old = """                        config: NeshanMapConfig(
                          initialCenter: LatLng(_resolvedWorkArea!.latitude, _resolvedWorkArea!.longitude),
                          initialZoom: 14,
                        ),
                      ),"""
new = """                        config: NeshanMapConfig(
                          initialCenter: LatLng(_resolvedWorkArea!.latitude, _resolvedWorkArea!.longitude),
                          initialZoom: 14,
                        ),
                        polygons: _resolvedWorkArea!.polygons,
                      ),"""
if new not in source:
    if old not in source:
        raise SystemExit("Daily map polygon insertion anchor missing")
    daily.write_text(source.replace(old, new, 1), encoding="utf-8")
daily_source = daily.read_text(encoding="utf-8")
daily_source = daily_source.replace(
    "initialZoom: 14,",
    "initialZoom: _resolvedWorkArea!.districtNumber != null ? 11 : 14,",
    1,
)
daily.write_text(daily_source, encoding="utf-8")

map_file = root / "lib/screens/map_screen.dart"
map_source = map_file.read_text(encoding="utf-8")
if "import '../services/work_area_service.dart';" not in map_source:
    map_source = map_source.replace("import '../services/app_settings_service.dart';", "import '../services/app_settings_service.dart';\\nimport '../services/work_area_service.dart';", 1)
if "List<NeshanPolygon> _workAreaPolygons" not in map_source:
    map_source = map_source.replace("bool _showingWorkArea = false;", "bool _showingWorkArea = false;\\n  List<NeshanPolygon> _workAreaPolygons = const [];", 1)
if "final selectedWorkArea = workAreaFocus" not in map_source:
    center_anchor = """        : (workArea ?? (gps != null ? GeoPoint(gps.latitude, gps.longitude) : manual));"""
    center_insert = center_anchor + """
    final selectedWorkArea = workAreaFocus
        ? await WorkAreaService.resolve(
            name: AppSettingsService.todayWorkAreaName() ?? '',
            searchCenter: workArea,
          )
        : null;"""
    if center_anchor not in map_source:
        raise SystemExit("Full map work-area center anchor missing")
    map_source = map_source.replace(center_anchor, center_insert, 1)
if "_workAreaPolygons = selectedWorkArea?.polygons" not in map_source:
    state_anchor = "_origin = origin; _showingWorkArea = workAreaFocus; _stops = stops;"
    if state_anchor not in map_source:
        raise SystemExit("Full map work-area state anchor missing")
    map_source = map_source.replace(state_anchor, state_anchor + "\\n      _workAreaPolygons = selectedWorkArea?.polygons ?? const [];", 1)
if "polygons: _showingWorkArea ? _workAreaPolygons : const []" not in map_source:
    map_anchor = """          markers: ["""
    if map_anchor not in map_source:
        raise SystemExit("Full map NeshanMap markers anchor missing")
    map_source = map_source.replace(map_anchor, """          polygons: _showingWorkArea ? _workAreaPolygons : const [],
          markers: [""", 1)
map_source = map_source.replace(
    "initialCenter: _origin ?? const LatLng(35.7219, 51.3347), initialZoom: 13,",
    "initialCenter: _origin ?? const LatLng(35.7219, 51.3347), initialZoom: _showingWorkArea && _workAreaPolygons.length > 1 ? 11 : 13,",
    1,
)
map_file.write_text(map_source, encoding="utf-8")
print("Tehran boundaries installed: %d neighborhoods across all 22 districts." % len(features))
