from pathlib import Path
import sys


def patch_service(source: str) -> str:
    import_line = "import 'app_settings_service.dart';"
    policy_import = import_line + "\nimport 'notification_schedule_policy.dart';"
    if policy_import not in source:
        if import_line not in source:
            raise SystemExit('Notification service import anchor not found')
        source = source.replace(import_line, policy_import, 1)

    method = """  Future<AndroidScheduleMode> _resolveAndroidScheduleMode() async {
    try {
      final android = _plugin.resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin>();
      final exactAllowed = await android?.canScheduleExactNotifications();
      return notificationScheduleModeFor(exactAllowed);
    } catch (_) {
      // Permission queries can fail on OEM builds; inexact scheduling is safe.
      return AndroidScheduleMode.inexactAllowWhileIdle;
    }
  }

"""
    if '_resolveAndroidScheduleMode()' not in source:
        anchor = '  /// Schedules (or reschedules) the 8:00 AM Iran-time daily reminder.'
        if anchor not in source:
            raise SystemExit('Notification scheduling method anchor not found')
        source = source.replace(anchor, method + anchor, 1)

    exact = 'androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,'
    fallback = 'androidScheduleMode: await _resolveAndroidScheduleMode(),'
    if exact in source:
        source = source.replace(exact, fallback)
    if 'androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,' in source:
        raise SystemExit('An exact-only notification schedule remains')
    if source.count(fallback) != 2:
        raise SystemExit('Expected daily and hourly schedules to use the safe policy')
    return source


def apply(root: Path) -> None:
    path = root / 'lib/services/notification_service.dart'
    original = path.read_text(encoding='utf-8')
    patched = patch_service(original)
    if patched != original:
        path.write_text(patched, encoding='utf-8')
        print('Patched daily and hourly notifications with exact/inexact permission fallback.')
    else:
        print('Notification schedule policy already applied.')


if __name__ == '__main__':
    apply(Path(sys.argv[1] if len(sys.argv) > 1 else '.'))
