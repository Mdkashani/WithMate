#!/usr/bin/env python3
"""Fetch and validate public Tehran boundary datasets for the personal WithMate build."""
from __future__ import annotations
import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(sys.argv[1])
GEO_DIR = ROOT / "assets" / "geo"
GEO_DIR.mkdir(parents=True, exist_ok=True)

SOURCES = {
    "tehran_neighborhoods_376.geojson": (
        "https://raw.githubusercontent.com/mjalalimanesh/tehran-districts-neighborhoods-map-geojson/5621a23d757789bfec3361b42777170c71b6a461/tehran_neighborhoods_376.geojson",
        300,
    ),
    "tehran_districts_22.geojson": (
        "https://raw.githubusercontent.com/mjalalimanesh/tehran-districts-neighborhoods-map-geojson/5621a23d757789bfec3361b42777170c71b6a461/tehran_districts_22.geojson",
        22,
    ),
}

def validate(name: str, payload: dict, minimum: int) -> None:
    if payload.get("type") != "FeatureCollection":
        raise SystemExit(f"{name}: expected GeoJSON FeatureCollection")
    features = payload.get("features")
    if not isinstance(features, list) or len(features) < minimum:
        raise SystemExit(f"{name}: too few features: {len(features) if isinstance(features, list) else 'invalid'}")
    property_keys = sorted({key for f in features if isinstance(f, dict)
                            for key in (f.get("properties") or {}).keys()})
    geometry_types = sorted({(f.get("geometry") or {}).get("type", "missing")
                             for f in features if isinstance(f, dict)})
    if not geometry_types or any(t not in {"Polygon", "MultiPolygon"} for t in geometry_types):
        raise SystemExit(f"{name}: unexpected geometry types {geometry_types}")
    valid = 0
    for feature in features:
        geometry = feature.get("geometry") or {}
        coords = geometry.get("coordinates")
        if isinstance(coords, list) and coords:
            valid += 1
    if valid != len(features):
        raise SystemExit(f"{name}: invalid or empty geometry in {len(features)-valid} features")
    print(f"BOUNDARY_DATA {name}: features={len(features)} geometry={geometry_types} property_keys={property_keys}")

for filename, (url, minimum) in SOURCES.items():
    target = GEO_DIR / filename
    request = urllib.request.Request(url, headers={"User-Agent": "WithMate-Personal-Build/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        raw = response.read()
    payload = json.loads(raw.decode("utf-8-sig"))
    validate(filename, payload, minimum)
    target.write_bytes(raw)
    print(f"Downloaded {filename}: {len(raw)} bytes")

pubspec = ROOT / "pubspec.yaml"
text = pubspec.read_text(encoding="utf-8")
asset_line = "    - assets/geo/\n"
if "assets/geo/" not in text:
    if "\nflutter:\n" not in text:
        raise SystemExit("pubspec.yaml has no flutter section")
    if "\n  assets:\n" in text:
        marker = "\n  assets:\n"
        pos = text.index(marker) + len(marker)
        text = text[:pos] + asset_line + text[pos:]
    else:
        text = text.replace("\nflutter:\n", "\nflutter:\n  assets:\n" + asset_line, 1)
    pubspec.write_text(text, encoding="utf-8")
print("Tehran boundary GeoJSON assets registered in pubspec.yaml")
