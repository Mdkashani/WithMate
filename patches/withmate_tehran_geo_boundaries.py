from pathlib import Path
import json
import shutil
import sys
import urllib.request

root = Path(sys.argv[1])
url = "https://raw.githubusercontent.com/sadegh-khan/tehran-map-geojson/main/tehran_districts_area_map.geojson"
asset = root / "assets/geo/tehran_neighborhoods.geojson"
asset.parent.mkdir(parents=True, exist_ok=True)
request = urllib.request.Request(url, headers={"User-Agent": "WithMate/1.0"})
with urllib.request.urlopen(request, timeout=45) as response:
    data = json.loads(response.read().decode("utf-8-sig"))
features, districts = [], set()
for feature in data.get("features", []):
    props = feature.get("properties") or {}
    geometry = feature.get("geometry") or {}
    name = str(props.get("name") or "").strip()
    district = str(props.get("mantaghe") or "").strip()
    if name and district.isdigit() and 1 <= int(district) <= 22 and geometry.get("type") in ("Polygon", "MultiPolygon") and geometry.get("coordinates"):
        features.append(feature)
        districts.add(int(district))
if len(features) < 300 or districts != set(range(1, 23)):
    raise SystemExit("Tehran GeoJSON validation failed: %d features, districts=%s" % (len(features), sorted(districts)))
data["features"] = features
asset.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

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
print("Tehran boundaries installed: %d neighborhoods across all 22 districts." % len(features))
