from pathlib import Path
import sys

root = Path(sys.argv[1])

checks = {
    "interactive overlay flag": (
        "lib/services/overlay_service.dart",
        "flag: OverlayFlag.focusPointer",
    ),
    "bounded GPS permission wait": (
        "lib/services/location_service.dart",
        "const Duration(seconds: 5), onTimeout: () => false",
    ),
    "cached GPS fallback": (
        "lib/services/location_service.dart",
        "Geolocator.getLastKnownPosition()",
    ),
    "non-blocking map state": (
        "lib/screens/map_screen.dart",
        "_routeLoading = _mapKey.isNotEmpty && stops.isNotEmpty",
    ),
    "map key error shown": (
        "lib/screens/map_screen.dart",
        "کلید Web نقشه نشان تنظیم نشده است.",
    ),
    "manual recenter action": (
        "lib/screens/map_screen.dart",
        "Future<void> _locateMe()",
    ),
    "live boundary polyline": (
        "lib/screens/work_area_editor_screen.dart",
        "_controller.updatePolylines",
    ),
    "draft polygon updates": (
        "lib/screens/work_area_editor_screen.dart",
        "_controller.updatePolygons",
    ),
    "locate work-area centre": (
        "lib/screens/work_area_editor_screen.dart",
        "Future<void> _locateMe()",
    ),
    "dashboard brand hero": (
        "lib/screens/dashboard_screen.dart",
        "const WithMateLogo(size: 62)",
    ),

    "confirmed offer reaches background processor": (
        "lib/overlay/profitability_overlay.dart",
        "'type': 'confirmedOffer'",
    ),
    "overlay confirmation busy guard": (
        "lib/overlay/profitability_overlay.dart",
        "if (_confirmBusy || _confirmPackage == null) return;",
    ),
    "overlay confirmation error feedback": (
        "lib/overlay/profitability_overlay.dart",
        "_confirmError =",
    ),
    "Persian fare digit normalization": (
        "lib/overlay/profitability_overlay.dart",
        "const fa = '۰۱۲۳۴۵۶۷۸۹';",
    ),
}

missing = []
for label, (relative, needle) in checks.items():
    path = root / relative
    if not path.exists() or needle not in path.read_text(encoding="utf-8"):
        missing.append(label)

if missing:
    raise SystemExit("Runtime UX regression checks failed: " + ", ".join(missing))

print("Runtime UX regression checks passed: " + str(len(checks)))
