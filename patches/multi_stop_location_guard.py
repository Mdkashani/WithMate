def patch_route_center(source):
    old = """  final center = rider ?? AppSettingsService.manualCityCoords() ??
      const GeoPoint(35.6892, 51.3890);"""
    new = """  final center = rider ?? AppSettingsService.manualCityCoords();
  if (center == null) {
    return {
      'routeStatus': 'failed',
      'routeMessage': 'برای پیدا کردن نشانی‌ها، موقعیت مکانی یا شهر محل فعالیت را مشخص کنید.',
    };
  }"""
    if new in source:
        return source
    if old not in source:
        raise SystemExit("Patch anchor not found: multi-stop route center fallback")
    return source.replace(old, new, 1)
