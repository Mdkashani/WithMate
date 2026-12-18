from pathlib import Path
import json, re, sys, urllib.request
root = Path(sys.argv[1])
url = "https://raw.githubusercontent.com/sadegh-khan/tehran-map-geojson/main/tehran_districts_area_map.geojson"
asset = root / "assets/geo/tehran_neighborhoods.geojson"
asset.parent.mkdir(parents=True, exist_ok=True)
req = urllib.request.Request(url, headers={"User-Agent":"WithMate/1.0"})
with urllib.request.urlopen(req, timeout=45) as r:
    data = json.loads(r.read().decode("utf-8-sig"))
features = []
districts = set()
for f in data.get("features", []):
    p, g = f.get("properties") or {}, f.get("geometry") or {}
    name, d = str(p.get("name") or "").strip(), str(p.get("mantaghe") or "").strip()
    if name and d.isdigit() and 1 <= int(d) <= 22 and g.get("type") in ("Polygon","MultiPolygon") and g.get("coordinates"):
        features.append(f); districts.add(int(d))
if len(features) < 300 or districts != set(range(1,23)):
    raise SystemExit("Tehran GeoJSON validation failed: %d features / %s" % (len(features), sorted(districts)))
data["features"] = features
asset.write_text(json.dumps(data, ensure_ascii=False, separators=(",",":")), encoding="utf-8")
p = root / "pubspec.yaml"
s = p.read_text(encoding="utf-8")
line = "    - assets/geo/tehran_neighborhoods.geojson"
if line not in s:
    if re.search(r"(?m)^  assets:\\s*$", s):
        s = re.sub(r"(?m)^(  assets:\\s*)$", r"\\1\\n"+line, s, count=1)
    else:
        s = re.sub(r"(?m)^(flutter:\\s*)$", r"\\1\\n  assets:\\n"+line, s, count=1)
    p.write_text(s, encoding="utf-8")
print("Tehran boundaries: %d neighborhoods / 22 districts" % len(features))
